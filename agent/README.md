# Agente Windows

## Executar em desenvolvimento

```powershell
cd agent
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8765
```

Endpoints iniciais:
- `GET /health`
- `GET /api/v1/metrics`
- `WS /ws/metrics`

Neste primeiro bootstrap, CPU e memória usam métricas do sistema operacional. GPU e temperaturas ainda aparecem como indisponíveis até integrar sensores reais. O agente ainda não oferece endpoints de controle remoto. Antes de adicionar comandos de sistema, será implementado pareamento autenticado e validação de ações.
