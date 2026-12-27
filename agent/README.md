# Agente Windows

## Executar em desenvolvimento

```powershell
cd agent
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8765
```

## Modelo e persistência (etapa 2)

- `deck_schema.py`: modelos Pydantic validados para perfis, páginas, botões, estilos e ações.
- `storage.py`: armazenamento SQLite local, sem nuvem.
- Banco padrão: `%LOCALAPPDATA%\PUBGDeck\deck.sqlite3`.
- Na primeira execução, cria perfis iniciais PUBG e Geral com botões de exemplo.
- Cada gravação incrementa a revisão do layout.
- `test_deck_storage.py`: testes unitários para criação, persistência, revisão e validação de ações.

Endpoints disponíveis:
- `GET /health`: saúde do agente e revisão do deck.
- `GET /api/v1/metrics`: CPU e RAM do Windows.
- `GET /api/v1/deck`: snapshot do layout, somente leitura para o cliente Android.
- `GET /api/v1/actions`: catálogo de ações para o futuro editor Windows.
- `WS /ws/metrics`: telemetria periódica.

## Limitações atuais e segurança

O endpoint do deck é somente leitura. Ainda não existe editor visual nem execução remota de ações. O catálogo descreve ações permitidas, mas não as executa. CPU e memória usam métricas reais do sistema operacional; GPU e temperaturas ainda aparecem como indisponíveis até integrar sensores reais.

O serviço ainda não possui pareamento/autenticação. Use apenas em rede local confiável e não faça encaminhamento de porta para a internet. Antes de habilitar comandos remotos ou edição pela rede, será implementado pareamento autenticado e validação de cada ação.
