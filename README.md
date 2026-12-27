# PUBG Deck

Aplicativo de controle e monitoramento do PC gamer pelo Android, conectado pela rede Wi-Fi local.

## Conceito principal
O **executável Windows é o editor e a central de configuração**. O **APK Android é somente o deck de execução**: recebe o layout configurado no PC e executa os botões ao tocar. O Android não permite arrastar, mover ou editar botões.

No Windows, o usuário poderá montar telas no estilo Stream Deck: arrastar e soltar botões, criar páginas e perfis, escolher ícones, imagens, cores, tamanhos, posições e configurar a ação ou atalho de cada botão. Também poderá definir quantas colunas e linhas terá cada página.

O APK será responsivo para smartphones e tablets Android de diferentes tamanhos. Ele adaptará o tamanho e a disposição visual dos controles à tela disponível, sem modificar o layout salvo no Windows e sem oferecer ferramentas de edição no celular.

## Temas planejados
- PUBG Tactical (padrão)
- Cyber Neon
- Toxic Green
- Violet Pulse
- Clean Light

## Arquitetura
- Android: React + TypeScript + Capacitor, empacotado como APK instalável diretamente.
- Windows: aplicativo desktop com editor visual e agente local Python.
- Comunicação: Wi-Fi local, com pareamento autenticado antes de liberar comandos.
- Hardware: integração planejada com LibreHardwareMonitor.
- Configurações: SQLite local no PC, com backup local.

## Estado atual
- **Etapa 1 concluída:** bootstrap, protótipo Android e pipeline para compilar APK debug.
- **Etapa 2 implementada no código:** modelo validado de perfis/páginas/botões/ações, banco SQLite, grade configurável por página (linhas e colunas) e validação dos limites dos botões.
- **Ainda em desenvolvimento:** editor visual Windows, pareamento, sincronização real, execução de ações, responsividade final e sensores GPU/temperatura.

O APK existente é um protótipo visual. Ainda não deve ser tratado como controle remoto funcional.
