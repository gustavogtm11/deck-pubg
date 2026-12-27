import { useMemo, useState, type CSSProperties, type ReactNode } from 'react';
import { Activity, Cpu, Gamepad2, Gauge, HardDrive, Monitor, Settings2, Volume2, Wifi, Zap } from 'lucide-react';
import { themes, type ThemeKey } from './themes';

type Tab = 'dashboard' | 'pubg' | 'audio' | 'system' | 'settings';

export default function App() {
  const [theme, setTheme] = useState<ThemeKey>('pubg');
  const [tab, setTab] = useState<Tab>('dashboard');
  const [pcAddress, setPcAddress] = useState('');
  const current = themes[theme];
  const css = useMemo(() => ({
    '--bg': current.colors.bg, '--panel': current.colors.panel, '--panel2': current.colors.panel2,
    '--text': current.colors.text, '--muted': current.colors.muted, '--accent': current.colors.accent,
    '--accent2': current.colors.accent2, '--danger': current.colors.danger
  } as CSSProperties), [current]);

  const nav = [
    { id: 'dashboard' as const, label: 'Painel', icon: Gauge },
    { id: 'pubg' as const, label: 'PUBG', icon: Gamepad2 },
    { id: 'audio' as const, label: 'Áudio', icon: Volume2 },
    { id: 'system' as const, label: 'Sistema', icon: Monitor },
    { id: 'settings' as const, label: 'Ajustes', icon: Settings2 }
  ];

  return <main className="app" style={css}>
    <header className="topbar">
      <div className="brand"><div className="brand-mark"><Gamepad2 size={22}/></div><div><strong>PUBG DECK</strong><small>PC COMMAND CENTER</small></div></div>
      <div className="connection"><span className="pulse"/><span>AGUARDANDO PC</span></div>
    </header>
    <section className="hero">
      <div className="eyebrow">BATTLE STATION / LOCAL NETWORK</div>
      <h1>{tab === 'dashboard' ? 'CENTRAL DE COMANDO' : nav.find(n => n.id === tab)?.label.toUpperCase()}</h1>
      <p>Seu PC gamer, sob seu controle.</p>
    </section>
    <nav className="nav">{nav.map(item => { const Icon = item.icon; return <button key={item.id} className={tab === item.id ? 'nav-item active' : 'nav-item'} onClick={() => setTab(item.id)}><Icon size={18}/><span>{item.label}</span></button>; })}</nav>

    {tab === 'dashboard' && <section className="content">
      <div className="section-title"><span>MONITORAMENTO</span><small>AGUARDANDO LEITURA DOS SENSORES</small></div>
      <div className="metric-grid">
        <Metric icon={<Cpu/>} label="CPU" value="--" unit="%" detail="Uso do processador"/>
        <Metric icon={<Zap/>} label="GPU" value="--" unit="%" detail="Uso da placa de vídeo"/>
        <Metric icon={<Activity/>} label="RAM" value="--" unit="GB" detail="Memória em uso"/>
        <Metric icon={<HardDrive/>} label="TEMPERATURA" value="--" unit="°C" detail="Sensores disponíveis"/>
      </div>
      <div className="panel wide"><div className="panel-heading"><span>STATUS DA CONEXÃO</span><Wifi size={18}/></div><p>Instale e execute o agente Windows. Depois informe o endereço local do PC na tela de ajustes para parear os dispositivos.</p></div>
    </section>}

    {tab === 'pubg' && <section className="content">
      <div className="game-banner"><div className="game-tag">GAME PROFILE / 001</div><h2>BATTLEGROUNDS</h2><p>Perfil tático • PUBG para PC</p><div className="game-actions"><button className="primary" onClick={() => alert('O atalho será habilitado após conectar ao agente Windows.')}>ABRIR PUBG</button><button className="secondary" onClick={() => setTab('settings')}>CONFIGURAR PERFIL</button></div></div>
      <div className="section-title"><span>ATALHOS DO JOGO</span><small>PERSONALIZÁVEIS</small></div>
      <div className="shortcut-grid">{[['⌨','Teclas rápidas'],['◉','Alternar janela'],['▣','Captura de tela'],['⚙','Configurações']].map(([icon,label]) => <button className="shortcut" key={label} onClick={() => alert('Conecte o agente Windows para configurar este atalho.')}><b>{icon}</b><span>{label}</span></button>)}</div>
      <p className="notice">Atalhos serão enviados pelo agente Windows. O app não modifica arquivos do jogo nem interfere no anti-cheat.</p>
    </section>}

    {tab === 'audio' && <section className="content"><div className="section-title"><span>MIXER DE ÁUDIO</span><small>AGENTE WINDOWS NECESSÁRIO</small></div><div className="panel"><Volume2/><h3>Controle de volume por aplicativo</h3><p>Volume geral, microfone, saída de áudio e mixer individual serão disponibilizados após o pareamento.</p></div></section>}

    {tab === 'system' && <section className="content"><div className="section-title"><span>SISTEMA</span><small>TELEMETRIA LOCAL</small></div><div className="panel"><Monitor/><h3>Processos e desempenho</h3><p>Visualização de processos, memória, rede e atalhos do Windows. Ações de encerramento terão confirmação.</p></div></section>}

    {tab === 'settings' && <section className="content">
      <div className="section-title"><span>PERSONALIZAÇÃO</span><small>ESCOLHA SUA IDENTIDADE</small></div>
      <div className="theme-grid">{(Object.entries(themes) as [ThemeKey, typeof themes[ThemeKey]][]).map(([key, value]) => <button key={key} className={theme === key ? 'theme-card selected' : 'theme-card'} onClick={() => setTheme(key)}><div className="swatches">{[value.colors.bg,value.colors.panel,value.colors.accent,value.colors.accent2].map(c => <i key={c} style={{background:c}}/>)}</div><strong>{value.label}</strong><small>{value.description}</small></button>)}</div>
      <div className="panel connection-panel"><div className="panel-heading"><span>PAREAR COM O PC</span><Wifi size={18}/></div><label>Endereço local do PC</label><input value={pcAddress} onChange={e => setPcAddress(e.target.value)} placeholder="Ex.: 192.168.0.10"/><button className="primary" onClick={() => alert('O pareamento será ativado quando o agente Windows estiver pronto.')}>CONECTAR</button></div>
    </section>}

    <footer><span>PUBG DECK</span><span>LOCAL • PRIVATE • GAMING</span></footer>
  </main>;
}

function Metric({icon,label,value,unit,detail}:{icon:ReactNode,label:string,value:string,unit:string,detail:string}) {
  return <article className="metric"><div className="metric-head">{icon}<span>{label}</span><i/></div><div className="metric-value">{value}<small>{unit}</small></div><p>{detail}</p><div className="meter"><i/></div></article>;
}
