"""ADK 2 graph: validation -> five siblings -> durable join -> completion."""
from uuid import uuid4
from google.adk import Context, Event, Workflow
from google.adk.apps import App
from google.adk.events.request_input import RequestInput
from google.adk.plugins.base_plugin import BasePlugin
from google.adk.workflow import JoinNode, node
from .interpreter import Extracted
from .policy import email_for, normalize, plan


class AuditPlugin(BasePlugin):
    def __init__(self, store):
        super().__init__(name='auditoria')
        self.store=store

    async def on_event_callback(self, *, invocation_context, event):
        self.store.audit(invocation_context.session.id, 'workflow',
                         {'autor':event.author,'no':event.node_info.path,
                          'evento_id':event.id,'pausa':sorted(event.long_running_tool_ids or [])})


async def validate(request, directory):
    if request['tipo'] not in ('admissao','desligamento'):
        return 'tipo', 'Informe admissão ou desligamento.', None
    try:
        email=email_for(request['pessoa'] or '')
    except ValueError as exc:
        return 'pessoa', str(exc), None
    collaborator=await directory.call('consultar_colaborador',nome_ou_email=request['pessoa'])
    if request['tipo']=='desligamento':
        if not collaborator.get('encontrado'):
            return 'pessoa','Qual colaborador ativo deve ser desligado?',None
        request.update(pessoa=collaborator['nome'])
        return None,None,{'email':collaborator['email']}
    if collaborator.get('encontrado'):
        raise ValueError('Admissão de colaborador já ativo está fora do escopo')
    team=await directory.call('consultar_time',nome_ou_id=request['time'] or '')
    if not team.get('encontrado'):
        return 'time',f'Qual é o time de {request["pessoa"]}? Informe um time válido do diretório.',None
    catalog=await directory.call('listar_cargos')
    job=next((c for c in catalog['cargos'] if normalize(request['cargo'] or '') in
              (normalize(c['id']),normalize(c['nome']))),None)
    if not job:
        return 'cargo','Qual é o cargo? Informe um cargo válido do diretório.',None
    level=normalize(request['nivel'] or '')
    if level not in catalog['niveis']:
        return 'nivel','Qual é o nível? Informe um nível válido do diretório.',None
    request.update(time=team['id'],cargo=job['id'],nivel=level)
    return None,None,{'email':email,'gestor':team['gestor']}


def build_app(store, directory, interpreter, systems):
    @node(rerun_on_resume=True)
    async def interpretar_validar(ctx: Context):
        key=ctx.session.id
        obj=store.get(key)
        pending=obj['pendencia']
        response=ctx.resume_inputs.get(pending['id']) if pending else None
        if response is not None:
            extracted=await interpreter.extract(response['texto'],obj['pedido'],pending['campo'])
        elif obj['pedido'] is None:
            extracted=await interpreter.extract(ctx.state['texto'])
        else:
            extracted=obj['pedido']
        request=Extracted.model_validate(extracted).model_dump()
        field,message,identity=await validate(request,directory)
        obj['pedido']=request
        store.audit(key,'pedido_estruturado',request)
        if field:
            pending={'id':str(uuid4()),'tipo':'dado_faltante','mensagem':message,'campo':field}
            obj.update(situacao='aguardando_resposta',pendencia=pending)
            store.save(obj); store.audit(key,'pergunta_rh',pending)
            yield RequestInput(interrupt_id=pending['id'],message=message,response_schema={'type':'object','properties':{'texto':{'type':'string'}},'required':['texto']})
            return
        obj['pendencia']=None
        store.save(obj)
        ctx.state['identidade']=identity
        yield Event(output={'pedido_id':key})

    async def execute_system(ctx, system):
        key=ctx.session.id; obj=store.get(key); request=obj['pedido']
        email=ctx.state['identidade']['email']
        if request['tipo']=='desligamento':
            results=await systems.revoke(key,email,system); bucket='revogados'
        else:
            regular,_=plan(request['time'],request['nivel'])
            results=await systems.create(key,email,regular,system); bucket='criados'
        obj=store.get(key)
        obj['acessos'][bucket].extend(results)
        store.save(obj)
        return system

    @node
    async def email(ctx: Context):
        return await execute_system(ctx,'email')

    @node
    async def github(ctx: Context):
        return await execute_system(ctx,'github')

    @node
    async def chat(ctx: Context):
        return await execute_system(ctx,'chat')

    @node
    async def nuvem(ctx: Context):
        return await execute_system(ctx,'nuvem')

    @node(rerun_on_resume=True)
    async def sensiveis(ctx: Context):
        key=ctx.session.id; obj=store.get(key); request=obj['pedido']
        if request['tipo']=='desligamento':
            yield Event(output='sem_aprovacao'); return
        _,sensitive=plan(request['time'],request['nivel'])
        if not sensitive:
            yield Event(output='sem_sensiveis'); return
        pending=obj['pendencia']
        response=ctx.resume_inputs.get(pending['id']) if pending else None
        if response is None:
            pending={'id':str(uuid4()),'tipo':'aprovacao','mensagem':'Gestor aprova os acessos sensíveis?',
                     'gestor':ctx.state['identidade']['gestor'],'acessos':sensitive}
            obj.update(situacao='aguardando_resposta',pendencia=pending)
            store.save(obj); store.audit(key,'pergunta_gestor',pending)
            yield RequestInput(interrupt_id=pending['id'],message=pending['mensagem'],
                               payload=pending,response_schema={'type':'object','properties':{'aprovado':{'type':'boolean'}},'required':['aprovado']})
            return
        store.audit(key,'decisao_gestor',{'gestor':pending['gestor'],'aprovado':response['aprovado']})
        if response['aprovado']:
            import asyncio
            groups=await asyncio.gather(*(systems.create(key,ctx.state['identidade']['email'],sensitive,s)
                                          for s in ('email','github','chat','nuvem')))
            obj=store.get(key)
            for group in groups: obj['acessos']['criados'].extend(group)
        else:
            obj=store.get(key)
        obj['pendencia']=None; store.save(obj)
        yield Event(output='decisao_aplicada')

    @node
    async def concluir(ctx: Context):
        obj=store.get(ctx.session.id)
        obj.update(situacao='concluido',pendencia=None)
        store.save(obj); store.audit(ctx.session.id,'conclusao',obj['acessos'])
        return obj

    graph=Workflow(name='esteira',edges=[('START',interpretar_validar,
                   (email,github,chat,nuvem,sensiveis),JoinNode(name='juncao'),concluir)])
    return App(name='esteira',root_agent=graph,plugins=[AuditPlugin(store)])
