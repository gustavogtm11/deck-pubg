# PUBG Deck

Aplicativo de controle e monitoramento do PC gamer pelo Android, conectado pela rede Wi-Fi local.

## Conceito principal

O **executável Windows é o editor e a central de configuração**. O **APK Android é somente o deck de execução**: recebe o layout configurado no PC e executa os botões ao tocar. O Android não permite arrastar, mover ou editar botões.

## O que já está implementado

### Editor Windows
- Aplicativo desktop PySide6, empacotado como executável Windows pelo GitHub Actions.
- Grade por página com 1 a 12 colunas e linhas.
- Arrastar e reposicionar botões no canvas.
- Criar e excluir botões e páginas.
- Criar, renomear e excluir perfis.
- Renomear páginas.
- Configurar tema global do deck.
- Editar rótulo, ação, parâmetros JSON, tamanho, cores, ícone e referência de imagem.
- Persistência SQLite local em `%LOCALAPPDATA%\PUBGDeck\deck.sqlite3`.
- Exibe IP local e PIN de pareamento.

### Android
- APK instalável diretamente, sem Play Store.
- Recebe perfis, páginas, linhas, colunas e botões do Windows.
- Renderiza a grade de forma responsiva para smartphones e tablets.
- Layout somente leitura: não há edição, arraste nem reposicionamento no APK.
- Mostra métricas reais de CPU e RAM e, quando disponível, uso/memória/temperatura de GPU NVIDIA via nvidia-smi.
- Temas aplicados a partir da configuração Windows.
- Exibe ícones conhecidos e imagens configuradas por URL acessível ao celular.

### Comunicação e ações
- Pareamento inicial por PIN de seis dígitos.
- Token local após pareamento e limite de tentativas incorretas.
- O agente valida se o botão e a ação recebidos correspondem ao layout salvo no Windows.
- Ações permitidas: abrir aplicativo/atalho, abrir endereço HTTP/HTTPS, atalhos de teclado permitidos, volume geral, comandos de mídia, mostrar área de trabalho, bloquear estação e abrir Gerenciador de Tarefas.
- Não há execução de comandos de shell arbitrários.

## Instalação (arquivos gerados pelo GitHub Actions)

Na página de uma execução concluída em **Actions**, baixe os artefatos:
- `pubg-deck-windows-installer`: instalador `PUBGDeck-Setup.exe`.
- `pubg-deck-windows`: executável portátil `PUBGDeck.exe`.
- `pubg-deck-debug-apk`: APK Android instalável diretamente.

No Windows, execute o instalador e permita o acesso à rede privada quando o Firewall do Windows solicitar. Abra o PUBG Deck, mantenha o PC e o Android na mesma rede Wi-Fi, informe no APK o IP e o PIN exibidos no editor e toque em **Parear e sincronizar**. Não publique nem encaminhe a porta 8765 para a internet.

O APK atual é uma compilação **debug**, adequada para instalação manual e testes, não um pacote de produção assinado. O Windows installer ainda não possui assinatura digital, portanto o SmartScreen pode exibir o aviso de editor desconhecido.

## Arquitetura

- Android: React + TypeScript + Capacitor.
- Windows: PySide6 + agente Python/FastAPI.
- Comunicação: Wi-Fi local, porta TCP 8765.
- Configurações: SQLite local no PC.
- APK: build debug gerado pelo GitHub Actions.

## Limitações que ainda faltam

- Sensores NVIDIA estão disponíveis via nvidia-smi; temperatura de CPU e sensores AMD/Intel ainda faltam.
- Mixer individual por aplicativo tem ação de volume fixa configurável por botão; painel visual com sliders por aplicativo ainda falta.
- Seletor de arquivos/imagens e biblioteca de ícones ainda precisam de refinamento. O editor aceita nomes de ícones e URLs de imagem.
- Backup/importação/exportação ainda não tem interface.
- A conexão HTTP local é indicada apenas para rede Wi-Fi privada confiável. Não encaminhe a porta 8765 para a internet.
- O projeto ainda precisa de testes em aparelhos Android reais e em diferentes tamanhos/orientações.
- O APK gerado é debug, não é uma versão de produção assinada.

## Compilar localmente

### Windows
```powershell
cd agent
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python windows_editor.py
```

### Android
```powershell
cd app
npm install
npm run build
npx cap add android
npx cap sync android
node scripts/allow-lan-http.mjs
```

Depois, compile o projeto Android pelo Gradle/Android Studio.
