"""JSON API with durable ADK pauses and rejection of consumed pending IDs."""
import asyncio
from contextlib import asynccontextmanager
import os
from pathlib import Path
from uuid import uuid4
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from google.adk import Runner
from google.adk.sessions.sqlite_session_service import SqliteSessionService
from google.genai import types
from .directory import Directory
from .interpreter import Interpreter
from .storage import Store
from .systems import Systems
from .workflow import build_app

class OpenRequest(BaseModel):
    texto: str = Field(min_length=1)

class Answer(BaseModel):
    pendencia_id: str
    resposta: dict

def create_app(*, db_dir=None, interpreter=None):
    folder=Path(db_dir or os.environ.get('ESTEIRA_STATE_DIR','var/esteira'))
    folder.mkdir(parents=True,exist_ok=True)
    store=Store(folder/'pedidos.sqlite3')
    sessions=SqliteSessionService(str(folder/'sessoes.sqlite3'))
    directory=Directory(os.environ.get('DIRETORIO_MCP_URL','http://127.0.0.1:8765/mcp'))
    systems=Systems(os.environ.get('NIMBUS_URL','http://127.0.0.1:8100'),store)
    runner=Runner(app=build_app(store,directory,interpreter or Interpreter(),systems),session_service=sessions)
    lock=asyncio.Lock()
    @asynccontextmanager
    async def lifespan(app):
        yield
        await runner.close()
    app=FastAPI(title='Esteira de Acessos',lifespan=lifespan)
    app.state.runner=runner
    def find(key):
        obj=store.get(key)
        if obj is None: raise HTTPException(404,'Pedido inexistente')
        return obj
    async def run(key,message):
        try:
            async for _ in runner.run_async(user_id='rh',session_id=key,new_message=message):
                pass
        except Exception as exc:
            store.audit(key,'falha',{'erro':type(exc).__name__,'mensagem':str(exc)})
            obj=find(key); obj.update(situacao='falhou',pendencia=None); store.save(obj)
        return find(key)
    @app.post('/pedidos',status_code=201)
    async def abrir(body: OpenRequest):
        async with lock:
            key=str(uuid4())
            obj={'pedido_id':key,'situacao':'falhou','pendencia':None,'pedido':None,
                 'acessos':{'criados':[],'revogados':[]}}
            store.save(obj); store.audit(key,'pedido_recebido',{'texto':body.texto})
            await sessions.create_session(app_name='esteira',user_id='rh',session_id=key,state={'texto':body.texto})
            return await run(key,types.Content(role='user',parts=[types.Part(text=body.texto)]))
    @app.post('/pedidos/{key}/respostas')
    async def responder(key: str,body: Answer):
        async with lock:
            obj=find(key); pending=obj['pendencia']
            if not pending or pending['id']!=body.pendencia_id:
                raise HTTPException(409,'Pendência inexistente ou já respondida')
            if pending['tipo']=='aprovacao':
                if type(body.resposta.get('aprovado')) is not bool:
                    raise HTTPException(422,'aprovado deve ser booleano')
            elif not isinstance(body.resposta.get('texto'),str) or not body.resposta['texto'].strip():
                raise HTTPException(422,'texto obrigatório')
            store.audit(key,'resposta_humana',{'pendencia_id':body.pendencia_id,'resposta':body.resposta})
            message=types.Content(role='user',parts=[types.Part(function_response=types.FunctionResponse(
                id=body.pendencia_id,name='adk_request_input',response=body.resposta))])
            return await run(key,message)
    @app.get('/pedidos/{key}')
    async def consultar(key: str):
        return find(key)
    @app.get('/pedidos/{key}/trilha')
    async def trilha(key: str):
        find(key)
        return store.trail(key)
    return app

def main():
    from dotenv import load_dotenv
    import uvicorn
    load_dotenv()
    uvicorn.run(create_app(),host='127.0.0.1',port=8000)
