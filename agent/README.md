# Agente e editor Windows

## Executar em desenvolvimento

```powershell
cd agent
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python windows_editor.py
```

O editor abre a interface desktop e inicia o agente local na porta 8765. O agente disponibiliza somente endpoints de leitura/telemetria nesta etapa.

## Editor Windows

- Grade por página com colunas e linhas configuráveis (1 a 12).
- Canvas com seleção e arraste dos botões para reposicionamento.
- Adicionar e excluir botões e criar páginas.
- Editar rótulo, ação, parâmetros JSON, largura/altura e cores.
- Persistência SQLite em `%LOCALAPPDATA%\PUBGDeck\deck.sqlite3`.
- Perfis iniciais PUBG e Geral.
- O APK continua consumidor somente leitura. Ainda não há execução remota de ações.

## Gerar executável manualmente

```powershell
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name PUBGDeck windows_editor.py
```

## Endpoints

- `GET /health`
- `GET /api/v1/metrics`
- `GET /api/v1/deck`
- `GET /api/v1/actions`
- `WS /ws/metrics`

## Segurança e limitações

O agente ainda não tem pareamento/autenticação. Não encaminhe a porta 8765 para a internet. Os endpoints disponíveis nesta etapa são de leitura. A execução de ações remotas só será habilitada depois do pareamento autenticado. CPU e RAM usam dados reais; GPU e temperaturas dependem da futura integração com sensores.
