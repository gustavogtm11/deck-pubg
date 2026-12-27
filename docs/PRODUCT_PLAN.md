# Plano do produto e arquitetura

## Regra central de experiência
**O Windows é o editor e a fonte de verdade das configurações. O Android é um controle remoto de execução, somente leitura.**

- No executável Windows, o usuário cria, renomeia, duplica e remove páginas e perfis.
- O editor Windows permite arrastar, soltar, redimensionar, alinhar e organizar botões/widgets em uma grade.
- Cada página terá controles próprios para definir a quantidade de **colunas e linhas**. O usuário poderá, por exemplo, criar uma grade 4x3, 6x4 ou outra combinação permitida.
- O editor deve mostrar a grade em tempo real e impedir que um botão ultrapasse os limites definidos.
- Cada botão é configurável: rótulo, ícone/imagem, cor, tamanho, posição, página, ação, parâmetros e atalho.
- O APK nunca oferece modo de edição, alças de arraste ou menus de configuração. Toques executam as ações atribuídas.
- O APK recebe a configuração publicada pelo Windows e mantém uma cópia local somente para exibição/uso offline, quando possível.
- Alterações feitas no editor Windows são sincronizadas ao Android pela rede Wi-Fi local.

## Responsividade Android
- O APK deverá funcionar em smartphones e tablets Android de diferentes dimensões e proporções de tela.
- A grade configurada no Windows é a referência lógica do layout. O Android calcula o tamanho dos botões e espaçamentos conforme a área disponível.
- Em telas estreitas, o deck reorganiza visualmente os controles para manter áreas de toque confortáveis, sem cortar rótulos ou botões.
- Em tablets e telas maiores, aproveita o espaço adicional e mantém o layout proporcional.
- A responsividade é automática, sem exigir configuração no celular.
- Não haverá edição, arraste ou redimensionamento de botões no Android. O usuário apenas toca para executar.
- A adaptação de tela nunca altera a configuração original salva no Windows.

## Fluxo de uso
1. Instalar e abrir o executável Windows.
2. Parear o celular por QR code ou código local seguro.
3. No editor Windows, escolher um perfil inicial (PUBG, Stream, Geral).
4. Criar páginas e definir a quantidade de colunas e linhas de cada uma.
5. Personalizar botões visualmente, por drag-and-drop, tamanho e aparência.
6. Definir a ação de cada botão usando ações pré-configuradas ou atalhos personalizados.
7. Publicar/sincronizar o layout para o celular.
8. No Android, tocar nos botões para executar. Não é possível mover ou editar os controles no deck.

## Navegação e perfis iniciais
- **Painel**: CPU, GPU, RAM, temperaturas, frequência e rede.
- **PUBG**: abrir o jogo, atalhos seguros e perfil visual do jogo.
- **Áudio**: volume geral, dispositivos e mixer por aplicativo quando suportado.
- **Sistema**: processos, memória, rede e atalhos do Windows.
- **Stream**: perfil inspirado em Stream Deck, com ações de mídia, áudio, apps e ferramentas de transmissão.
- Páginas e perfis adicionais são criados no editor Windows.

## Personalização do editor Windows
- Canvas em grade com arrastar e soltar, redimensionamento e snap opcional.
- Controles para quantidade de colunas e linhas por página, com pré-visualização imediata.
- Botões com texto, ícone, imagem, cor, fundo, borda, tamanho e posição configuráveis.
- Ações selecionadas em catálogo e atalhos de teclado definidos pelo usuário.
- Ações pré-configuradas entregues no perfil padrão, editáveis e substituíveis.
- Páginas múltiplas, pastas, navegação entre páginas e perfis por jogo/aplicativo.
- Backup e restauração das configurações.
- O editor é o único local de configuração. O APK não será usado para editar o deck.

## Temas
O editor Windows define o tema publicado para Android:
- PUBG Tactical: grafite, areia, amarelo e laranja.
- Cyber Neon: ciano e azul elétrico.
- Toxic Green: verde terminal.
- Violet Pulse: roxo e magenta.
- Clean Light: tema claro de alto contraste.

## Estado implementado

### Etapa 1: bootstrap
- Repositório, protótipo visual Android e pipeline GitHub Actions para compilar um APK debug.
- O APK gerado até aqui é apenas protótipo, ainda não é o controle funcional.

### Etapa 2: modelo de deck e persistência
- Modelos Pydantic para configuração, perfis, páginas, botões, estilos e ações com validação.
- Cada página já armazena quantidade configurável de colunas e linhas (1 a 12).
- Coordenadas e dimensões dos botões são validadas para impedir que ultrapassem a grade.
- Banco SQLite local em `%LOCALAPPDATA%\PUBGDeck\deck.sqlite3`.
- Criação inicial de perfis PUBG e Geral com botões de exemplo.
- Revisão incrementada a cada gravação.
- API de leitura do layout publicado (`GET /api/v1/deck`) e catálogo de ações (`GET /api/v1/actions`).
- Testes unitários adicionados para persistência, validação de ações e limites da grade.

## Segurança e limites
- Pareamento autenticado na rede local será obrigatório antes de comandos remotos.
- Ações destrutivas, como encerrar processos, exigirão confirmação.
- Atalhos e comandos serão executados pelo agente Windows, não pelo APK diretamente.
- Não modificar arquivos do PUBG, injetar código no processo do jogo ou contornar anti-cheat.
- Métricas dependem dos sensores e drivers disponíveis; valores ausentes serão indicados como indisponíveis.
- O agente atual não possui autenticação nem endpoints de execução. Não o exponha à internet.

## Etapas restantes
3. **Editor Windows**: interface com controles de linhas/colunas, drag-and-drop e catálogo de ações.
4. **Sincronização**: pareamento, publicação do layout e atualização em tempo real para Android.
5. **Execução**: ações Windows, atalhos, áudio, abertura de programas e telemetria.
6. **Integrações gamer**: sensores reais, métricas GPU/CPU e perfis de jogos.
7. **Responsividade e empacotamento**: layouts adaptáveis para celulares/tablets, executável Windows e APK instalável, testes em dispositivos reais.
