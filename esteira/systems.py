"""HTTP reconciliation and bounded retries for the four external contracts."""
import asyncio
import hashlib
from urllib.parse import quote
import httpx
from .policy import all_resources


class Systems:
    def __init__(self, base_url, store, attempts=8):
        self.base_url, self.store, self.attempts = base_url, store, attempts

    async def request(self, key, method, path, *, allowed=(200,201,204), **kwargs):
        async with httpx.AsyncClient(base_url=self.base_url, timeout=120, trust_env=False) as client:
            for attempt in range(self.attempts):
                try:
                    response = await client.request(method, path, **kwargs)
                    self.store.audit(key, 'sistema', {'metodo':method, 'caminho':path,
                        'tentativa':attempt+1, 'status':response.status_code,
                        'resultado':response.json() if response.content else None})
                    if response.status_code in allowed:
                        return response.json() if response.content else None
                    if response.status_code not in (408,429,500,502,503,504):
                        response.raise_for_status()
                except httpx.TransportError as exc:
                    self.store.audit(key, 'sistema', {'metodo':method, 'caminho':path,
                        'tentativa':attempt+1, 'erro':type(exc).__name__})
                if attempt+1 < self.attempts:
                    await asyncio.sleep(min(.1 * 2**attempt, 2))
            raise RuntimeError(f'Retentativas esgotadas: {method} {path}')

    async def cloud_create(self, key, email, resource):
        # POST has no idempotency contract. Reconcile before EVERY attempt,
        # including ambiguous transport failures and write-then-504 responses.
        for attempt in range(self.attempts):
            existing = await self.request(key, 'GET', '/nuvem/papeis', params={'email':email})
            if any(a['email']==email and a['papel']==resource for a in existing['atribuicoes']):
                return
            try:
                async with httpx.AsyncClient(base_url=self.base_url, timeout=120, trust_env=False) as client:
                    response = await client.post('/nuvem/papeis', json={'email':email,'papel':resource})
                self.store.audit(key, 'sistema', {'metodo':'POST','caminho':'/nuvem/papeis',
                    'tentativa':attempt+1,'status':response.status_code,'resultado':response.json()})
                if response.status_code in (200,201):
                    return
                if response.status_code not in (408,429,500,502,503,504):
                    response.raise_for_status()
            except httpx.TransportError as exc:
                self.store.audit(key, 'sistema', {'metodo':'POST','caminho':'/nuvem/papeis',
                    'tentativa':attempt+1,'erro':type(exc).__name__})
            await asyncio.sleep(min(.1 * 2**attempt, 2))
        # Last ambiguous write may already have succeeded.
        existing = await self.request(key, 'GET', '/nuvem/papeis', params={'email':email})
        if not any(a['email']==email and a['papel']==resource for a in existing['atribuicoes']):
            raise RuntimeError('Retentativas da nuvem esgotadas')

    async def create(self, key, email, accesses, system):
        created=[]
        target=quote(email,safe='')
        for access in accesses:
            if access['sistema'] != system:
                continue
            resource=access['recurso']; encoded=quote(resource,safe='')
            if system=='email':
                await self.request(key,'POST','/email/contas',json={'email':email},allowed=(201,409))
                accounts=await self.request(key,'GET','/email/contas')
                if email not in accounts['contas']: raise RuntimeError('Conta não confirmada')
            elif system=='github':
                await self.request(key,'PUT',f'/github/times/{encoded}/membros/{target}')
            elif system=='chat':
                token=hashlib.sha256(f'{key}:{email}:{resource}'.encode()).hexdigest()
                await self.request(key,'POST',f'/chat/canais/{encoded}/membros',json={'email':email},
                                   headers={'Idempotency-Key':token})
            elif system=='nuvem':
                await self.cloud_create(key,email,resource)
            created.append(access)
        return created

    async def revoke(self,key,email,system):
        target=quote(email,safe=''); removed=[]
        if system=='email':
            accounts=await self.request(key,'GET','/email/contas')
            if email in accounts['contas']:
                await self.request(key,'DELETE',f'/email/contas/{target}',allowed=(204,404))
                removed.append({'sistema':system,'recurso':'conta'})
        elif system in ('github','chat'):
            prefix,segment,field=('github','times','membros') if system=='github' else ('chat','canais','registros')
            for resource in all_resources(system):
                path=f'/{prefix}/{segment}/{quote(resource,safe="")}/membros'
                listing=await self.request(key,'GET',path)
                members=listing[field]
                present=email in members if system=='github' else any(m['email']==email for m in members)
                if present:
                    await self.request(key,'DELETE',f'{path}/{target}',allowed=(204,404))
                    removed.append({'sistema':system,'recurso':resource})
        else:
            listing=await self.request(key,'GET','/nuvem/papeis',params={'email':email})
            for assignment in listing['atribuicoes']:
                if assignment['email']!=email: raise RuntimeError('Identidade da atribuição inconsistente')
                await self.request(key,'DELETE',f'/nuvem/papeis/{quote(assignment["id"],safe="")}',allowed=(204,404))
                removed.append({'sistema':system,'recurso':assignment['papel']})
        return removed
