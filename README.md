# PUBG Deck

Aplicativo de controle e monitoramento do PC gamer pelo Android, conectado pela rede Wi-Fi local.

## Conceito principal
O **executável Windows é o editor e a central de configuração**. O **APK Android é somente o deck de execução**: recebe o layout configurado no PC e executa os botões ao tocar. O Android não permite arrastar, mover ou editar botões.

No Windows, o usuário poderá montar telas no estilo Stream Deck: arrastar e soltar botões, criar páginas e perfis, escolher ícones, imagens, cores, tamanhos, posições e configurar a ação ou atalho de cada botão.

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
- **Etapa 2 implementada no código:** modelo validado de perfis/páginas/botões/ações, banco SQLite e endpoints de leitura do layout e catálogo de ações.
- **Ainda em desenvolvimento:** editor visual Windows, pareamento, sincronização real, execução de ações e sensores GPU/temperatura.

O APK existente é um protótipo visual. Ainda não deve ser tratado como controle remoto funcional.
