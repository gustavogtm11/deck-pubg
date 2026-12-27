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

## Arquitetura planejada
- Android: React + TypeScript + Capacitor, empacotado como APK instalável diretamente.
- Windows: aplicativo desktop com editor visual e agente local.
- Comunicação: Wi-Fi local, pareamento autenticado e sincronização de layouts.
- Hardware: sensores reais via LibreHardwareMonitor; métricas indisponíveis serão indicadas como indisponíveis.
- Configurações: armazenadas no PC, com backup local.

## PUBG e atalhos
O perfil PUBG poderá vir pré-configurado e ser totalmente editável. O aplicativo poderá abrir o jogo e executar atalhos genéricos suportados pelo Windows. Não modificará arquivos do PUBG, não fará injeção no processo do jogo nem tentará contornar o anti-cheat.

## Estado atual
Etapa 1: bootstrap inicial, interface Android de protótipo e pipeline de compilação APK. As funções de edição, sincronização e execução ainda estão em desenvolvimento.
