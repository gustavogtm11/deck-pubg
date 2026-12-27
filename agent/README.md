# Agente e editor Windows

## Executar em desenvolvimento

```powershell
cd agent
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python windows_editor.py
```

O editor abre a interface desktop, mostra o IP local e um PIN de seis dígitos, e inicia o agente na porta TCP 8765. Se o Firewall do Windows perguntar, permita acesso somente em redes privadas confiáveis.

## Editor Windows

- Grade por página com colunas e linhas configuráveis (1 a 12).
- Canvas com seleção e arraste dos botões para reposicionamento.
- Criar páginas, adicionar e excluir botões.
- Editar rótulo, ação, parâmetros JSON, largura/altura e cores.
- Persistência SQLite em `%LOCALAPPDATA%\PUBGDeck\deck.sqlite3`.
- Perfis iniciais PUBG e Geral.
- PIN e endereço IP apresentados na própria interface para parear o Android.

## Pareamento e controle Android

1. Execute o editor no Windows e mantenha-o aberto.
2. Conecte o celular à mesma rede Wi-Fi.
3. No APK, informe o IP exibido no Windows e o PIN de seis dígitos.
4. O Android recebe o layout do SQLite e mostra a grade sem permitir edição.
5. Toques enviam a ação associada ao botão. O agente só executa se o ID e a ação coincidirem com o botão atualmente salvo no Windows.

O primeiro pareamento cria um token local. O PIN não é publicado por endpoint; tentativas incorretas são limitadas. O token é armazenado localmente no aplicativo.

## Ações implementadas

- Abrir executáveis e atalhos configurados no Windows.
- Abrir endereços HTTP/HTTPS.
- Atalhos de teclado de uma lista permitida.
- Volume geral, volume individual de aplicativos (pycaw) e comandos de mídia.
- Mostrar área de trabalho, bloquear estação e abrir Gerenciador de Tarefas.
- Navegação entre páginas do deck no próprio Android.

Não há execução de comandos de shell arbitrários. Ações são uma lista permitida e validadas no agente.

Exemplos de parâmetros no campo JSON do editor:
- Abrir aplicativo: `{"path":"C:\\Program Files\\MeuApp\\app.exe"}`
- Atalho: `{"keys":["CTRL","SHIFT","ESC"]}`
- Volume geral: `{"direction":"down","step":5}`
- Volume de aplicativo: `{"process":"chrome.exe","level":25}`

O volume por aplicativo usa o nome do processo em execução e define um nível fixo de 0 a 100%. Para montar um controle deslizante visual por aplicativo no Android, ainda será necessária uma etapa adicional.

## Compilar

O GitHub Actions gera dois artefatos de desenvolvimento:
- `PUBGDeck.exe`: editor e agente Windows.
- `app-debug.apk`: deck Android.

O APK é instalável diretamente, sem Play Store. A compilação debug ainda não é uma versão assinada para distribuição comercial.

## Endpoints

- `GET /health`: estado do agente.
- `POST /api/v1/pair`: pareamento com PIN.
- `GET /api/v1/metrics`: CPU e RAM, autenticado.
- `GET /api/v1/deck`: layout, autenticado.
- `GET /api/v1/actions`: catálogo, autenticado.
- `POST /api/v1/actions/execute`: executar ação configurada, autenticado.

## Limitações conhecidas

- GPU NVIDIA é consultada por nvidia-smi quando disponível; temperatura de CPU e sensores AMD/Intel ainda não estão integrados.
- Mixer individual por aplicativo ainda não está implementado.
- Ícones e imagens estão previstos no modelo de dados, mas a interface do editor ainda precisa de controles próprios para escolhê-los.
- O editor atual ainda não possui criação/renomeação de perfis nem exportação/importação de backup pela interface.
- A conexão deve ser usada somente em rede Wi-Fi privada confiável. Não encaminhe a porta 8765 para a internet.
- O acesso HTTP local é permitido no APK para falar com o agente da rede doméstica. Não use IPs públicos ou redes Wi-Fi desconhecidas.
