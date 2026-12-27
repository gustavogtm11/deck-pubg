# PUBG Deck

Aplicativo de controle e monitoramento do PC gamer pelo Android, conectado pela rede Wi-Fi local.

## Conceito principal
O **executável Windows é o editor e a central de configuração**. O **APK Android é somente o deck de execução**: recebe o layout configurado no PC e, futuramente, executará os botões ao tocar. O Android não permite arrastar, mover ou editar botões.

O editor Windows já está sendo implementado como aplicativo desktop: grade configurável por página, arraste de botões, criação de páginas e edição de rótulos, ações, parâmetros, dimensões e cores. As configurações ficam no SQLite local do PC.

O APK será responsivo para smartphones e tablets Android de diferentes tamanhos. Ele adaptará tamanho e disposição visual dos controles à tela disponível, sem modificar o layout salvo no Windows e sem oferecer ferramentas de edição no celular.

## Temas planejados
- PUBG Tactical (padrão)
- Cyber Neon
- Toxic Green
- Violet Pulse
- Clean Light

## Arquitetura
- Android: React + TypeScript + Capacitor, empacotado como APK instalável diretamente.
- Windows: aplicativo desktop PySide6 com editor visual e agente local Python.
- Comunicação: Wi-Fi local. Pareamento autenticado será exigido antes de liberar comandos.
- Hardware: integração planejada com LibreHardwareMonitor.
- Configurações: SQLite local no PC, com backup local.

## Estado atual
- Modelo validado de perfis/páginas/botões/ações, banco SQLite e grade configurável.
- Primeira interface desktop Windows criada, com canvas de grade, arraste/reposicionamento, criação de páginas, edição de botões e persistência local.
- Pipeline atualizado para testar o agente e gerar artefatos Windows e Android.
- Ainda em desenvolvimento: pareamento, sincronização final no APK, execução remota de ações, responsividade final e sensores GPU/temperatura.

O APK atual continua sendo um protótipo visual e ainda não deve ser tratado como controle remoto funcional.
