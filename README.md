# PUBG Deck

Aplicativo de controle e monitoramento do PC gamer pelo Android, conectado pela rede Wi-Fi local.

## Conceito principal

O **editor é uma aplicação web local**, aberta em `http://127.0.0.1:8765/editor`, sem deploy, domínio ou hospedagem. O agente Python roda no próprio PC, serve a interface HTML/CSS/JavaScript, mantém o SQLite e executa as ações do Windows. O **APK Android é somente o deck de execução**: recebe o layout configurado no PC e executa os botões ao tocar. O Android não permite arrastar, mover ou editar botões.

## O que já está implementado

### Editor web local
- Interface HTML, CSS e JavaScript servida pelo agente local.
- Administração da configuração restrita ao próprio computador.
- Grade, páginas, perfis, botões, ações e estilos editáveis pelo navegador.
- Grade por página com 1 a 12 colunas e linhas.
- Arrastar e reposicionar botões no canvas.
- Criar e excluir botões e páginas.
- Criar, renomear e excluir perfis.
- Renomear páginas.
- Configurar tema global do deck.
- Editar rótulo, ação, parâmetros JSON, tamanho, cores, ícone e referência de imagem.
- Persistência SQLite local em `%LOCALAPPDATA%\PUBGDeck\deck.sqlite3`.
- Exibe QR Code de pareamento e IP local, com conexão automática ao ler o código.

### Android
- APK instalável diretamente, sem Play Store.
- Recebe perfis, páginas, linhas, colunas e botões do Windows.
- Renderiza a grade de forma responsiva para smartphones e tablets.
- Layout somente leitura: não há edição, arraste nem reposicionamento no APK.
- Painel com indicadores selecionáveis de CPU, GPU, RAM, temperatura, VRAM, FPS, frame time, disco, rede, clocks e ventoinhas. Os indicadores dependem dos sensores e ferramentas disponíveis no PC.
- Temas aplicados a partir da configuração Windows.
- Exibe ícones conhecidos e imagens configuradas por URL acessível ao celular.

### Comunicação e ações
- Pareamento automático por QR Code ou manual por IP e PIN de seis dígitos.
- Token local após pareamento e limite de tentativas incorretas.
- O agente valida se o botão e a ação recebidos correspondem ao layout salvo no Windows.
- Ações permitidas: abrir aplicativo/atalho, abrir endereço HTTP/HTTPS, atalhos de teclado permitidos, volume geral, comandos de mídia, mostrar área de trabalho, bloquear estação e abrir Gerenciador de Tarefas.
- Não há execução de comandos de shell arbitrários.

## Iniciar no Windows

1. O iniciador exige Python 3.15 e tenta instalá-lo automaticamente pelo Windows Package Manager, se necessário. Se encontrar um ambiente virtual antigo criado com Python 3.12, ele o remove e recria com Python 3.15.
2. Extraia o pacote `PUBGDeck-Web.zip`.
3. Execute `Iniciar-PUBGDeck.bat`.
4. Na primeira execução, o script cria um ambiente Python 3.15 e instala as dependências. Ambientes antigos de versões anteriores são recriados automaticamente.
5. O navegador abre o editor local. Mantenha a janela do terminal aberta enquanto usar o deck.
6. Para conectar o APK, deixe o celular na mesma rede Wi-Fi e informe o IP e o PIN de pareamento mostrados no topo do editor.

Não há deploy, domínio, hospedagem ou instalador Windows. A primeira inicialização precisa de internet para baixar as dependências Python e o PresentMon oficial (para FPS). O agente usa a porta 8765 para a conexão com o APK. Não encaminhe essa porta para a internet.

## Conexão e diagnóstico

- O QR Code contém o IP local, a porta e o PIN. Depois da leitura, o APK testa o agente, faz o pareamento e carrega o deck sem exigir um segundo toque.
- O launcher cria uma regra do Firewall do Windows para a porta TCP 8765, limitada à sub-rede local. Se o UAC for recusado, execute o launcher como Administrador.
- PC e tablet precisam estar na mesma rede local. Redes de convidados, isolamento de clientes/AP isolation, VPNs ou redes mesh com isolamento podem impedir a comunicação mesmo com o mesmo nome de Wi-Fi.
- Se a conexão falhar, abra `http://127.0.0.1:8765/health` no navegador do PC. Deve aparecer `status: ok`. No tablet, o erro agora informa o endereço do PC e os pontos básicos a conferir.

## Telemetria gamer

- **PresentMon** é baixado pelo launcher para coletar FPS e frame time do jogo em execução. O projeto usa o executável oficial da Intel/GameTechDev.
- Para sensores adicionais de CPU, GPU, clocks, potência e ventoinhas, o agente tenta ler o endpoint local `http://127.0.0.1:8085/data.json` do LibreHardwareMonitor, se estiver instalado e com o servidor HTTP ativado.
- A disponibilidade de sensores varia conforme placa-mãe, processador, GPU, driver e permissões do Windows. O aplicativo não inventa valores: quando o sensor não está disponível, mostra `--`.

## Arquitetura

- Android: React + TypeScript + Capacitor.
- Windows: editor web local (HTML/CSS/JavaScript) + agente Python/FastAPI.
- Comunicação: Wi-Fi local, porta TCP 8765.
- Configurações: SQLite local no PC.
- APK: build debug gerado pelo GitHub Actions.

## Limitações que ainda faltam

- Sensores NVIDIA são lidos via nvidia-smi. Temperatura de CPU, clocks e ventoinhas dependem do endpoint local do LibreHardwareMonitor (quando instalado e com servidor HTTP ativado).
- Mixer individual por aplicativo tem ação de volume fixa configurável por botão; painel visual com sliders por aplicativo ainda falta.
- Seletor de arquivos/imagens e biblioteca de ícones ainda precisam de refinamento. O editor aceita nomes de ícones e URLs de imagem.
- Backup/importação/exportação ainda não tem interface.
- A conexão HTTP local é indicada apenas para rede Wi-Fi privada confiável. Não encaminhe a porta 8765 para a internet.
- FPS e frame time são capturados pelo PresentMon quando há jogo reconhecido em execução. Em algumas instalações, o Windows exige adicionar o usuário ao grupo **Performance Log Users** e entrar novamente na sessão.
- O projeto ainda precisa de testes em aparelhos Android reais e em diferentes tamanhos/orientações.
- O APK gerado é debug, não é uma versão de produção assinada.

## Compilar localmente

### Windows
Execute `Iniciar-PUBGDeck.bat` na raiz do pacote. Ele cria o ambiente virtual, instala as dependências e abre o editor local no navegador.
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


## Conexão automática e inicialização

- O agente Windows anuncia a presença do PC por UDP broadcast na porta **8766**, sem transmitir o PIN ou o token.
- O aplicativo Android escuta esse anúncio e localiza o PC automaticamente. O pareamento inicial consulta o PIN pela API local; após o pareamento, o token salvo permite reconexões sem novo PIN.
- O Firewall do Windows precisa permitir TCP **8765** (API) e UDP **8766** (descoberta), restritos à sub-rede local. Execute o novo `Iniciar-PUBGDeck.bat` e aceite a solicitação do Windows para criar as regras.
- O editor Windows abre em uma janela própria do Microsoft Edge (modo aplicativo). Se o Edge não estiver instalado nos caminhos padrão, o launcher abre o navegador padrão.
- No editor, marque **Abrir o PUBG Deck automaticamente quando o Windows iniciar** para registrar a inicialização no perfil atual do Windows. A opção pode ser desativada no mesmo local.
- O aplicativo Android usa a largura total da tela e respeita uma área superior para a barra de status do sistema.

A descoberta automática depende de o roteador permitir broadcasts entre os dispositivos. Redes de convidados ou isolamento de clientes podem bloquear esse tráfego mesmo quando a API TCP funciona.
