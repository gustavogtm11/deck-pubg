# PUBG Deck

Aplicativo de controle e monitoramento do PC gamer pelo Android, conectado pela rede Wi-Fi local.

## Objetivos
- APK Android instalável diretamente, sem publicação na Play Store.
- Aplicativo/agente Windows para expor métricas e executar ações locais autorizadas.
- Interface responsiva com páginas e widgets configuráveis.
- Temas selecionáveis, começando por **PUBG Tactical**.

## Temas planejados
- PUBG Tactical: grafite, areia, amarelo e laranja, inspirado em HUDs táticos.
- Cyber Neon: ciano e azul elétrico.
- Toxic Green: verde terminal.
- Violet Pulse: roxo e magenta.
- Clean Light: tema claro de alto contraste.

## Arquitetura planejada
- Android: React + TypeScript + Capacitor, empacotado como APK.
- Windows: agente local em Python, com API HTTP/WebSocket.
- Comunicação: Wi-Fi da mesma rede, com pareamento por código e chave local.
- Hardware: sensores reais via LibreHardwareMonitor; métricas indisponíveis serão exibidas como indisponíveis, nunca simuladas.
- Configurações: armazenamento local.

## PUBG e atalhos
O app poderá abrir o jogo, apresentar atalhos e enviar comandos de teclado genéricos quando permitido. Não modificará arquivos do PUBG, não fará injeção no processo do jogo nem tentará contornar o anti-cheat. A disponibilidade de controles específicos dependerá das interfaces suportadas pelo Windows e pelo próprio jogo.

## Estado
Bootstrap inicial. O APK final será gerado após implementação e validação do app Android e do agente Windows. A distribuição será por arquivo APK para instalação manual.
