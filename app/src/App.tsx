import { useCallback, useEffect, useMemo, useRef, useState, type CSSProperties, type ComponentType } from 'react';
import { Activity, Cpu, Gamepad2, Gauge, HardDrive, Monitor, Settings2, Wifi, Zap, ChevronLeft, ChevronRight, RefreshCw, LockKeyhole, Volume1, Volume2, Camera, Play, SkipForward, Lock } from 'lucide-react';
import { themes, type ThemeKey } from './themes';
import { BarcodeScanner, BarcodeFormat } from '@capacitor-mlkit/barcode-scanning';


const buttonIcons: Record<string, ComponentType<{ size?: number }>> = {
  'gamepad-2': Gamepad2, 'volume-1': Volume1, 'volume-2': Volume2,
  camera: Camera, activity: Activity, monitor: Monitor, play: Play,
  'skip-forward': SkipForward, lock: Lock
};

type Action = { type: string; parameters: Record<string, unknown> };
type DeckButton = { id: string; label: string; x: number; y: number; width: number; height: number; enabled: boolean; style: { background: string; foreground: string; border: string; border_width: number; radius: number; icon?: string | null; image?: string | null; font_size: number }; action: Action };
type Page = { id: string; name: string; columns: number; rows: number; buttons: DeckButton[] };
type Profile = { id: string; name: string; description: string; pages: Page[] };
type Deck = { revision: number; active_profile_id: string; theme: string; profiles: Profile[] };
type RunningProcess = { name: string; path?: string; is_game: boolean };
type Metrics = { host: string; cpu: { usage_percent: number; temperature_c?: number }; memory: { total_bytes: number; used_bytes: number; usage_percent: number }; gpu: { available: boolean; name?: string; usage_percent?: number; temperature_c?: number; memory_used_mb?: number; memory_total_mb?: number }; temperatures: { available: boolean; gpu_c?: number }; gaming?: { process_name?: string; fps?: number; frametime_ms?: number; available?: boolean; reason?: string }; sensors?: Array<{name:string;hardware:string;value:number;raw:string;sensor_type:string}>; disk?: {total_bytes:number;free_bytes:number;usage_percent:number}; network?: {download_bytes_sec:number;upload_bytes_sec:number} };

export default function App() {
  const [theme, setTheme] = useState<ThemeKey>((localStorage.getItem('deck-theme') as ThemeKey) || 'pubg');
  const [tab, setTab] = useState<'deck'|'dashboard'|'settings'>('deck');
  const [host, setHost] = useState(localStorage.getItem('deck-host') || '');
  const [code, setCode] = useState('');
  const [token, setToken] = useState(localStorage.getItem('deck-token') || '');
  const [deck, setDeck] = useState<Deck | null>(null);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [games, setGames] = useState<RunningProcess[]>([]);
  const metricOptions = ['cpu','gpu','ram','gpu_temp','cpu_temp','gpu_memory','gpu_power','fps','frametime','disk','download','upload','cpu_clock','gpu_clock','fan'];
  const [selectedMetrics, setSelectedMetrics] = useState<string[]>(() => { try { return JSON.parse(localStorage.getItem('deck-metrics') || '[\"cpu\",\"gpu\",\"ram\",\"gpu_temp\",\"fps\"]'); } catch { return ['cpu','gpu','ram','gpu_temp','fps']; } });
  const [profileId, setProfileId] = useState('');
  const [pageIndex, setPageIndex] = useState(0);
  const [connected, setConnected] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');
  const socketRef = useRef<WebSocket | null>(null);
  const pendingRef = useRef(new Map<string, { resolve: (value: any) => void; reject: (reason: Error) => void }>());
  const requestSequence = useRef(0);
  const current = themes[theme] || themes.pubg;
  const css = useMemo(() => ({
    '--bg': current.colors.bg, '--panel': current.colors.panel, '--panel2': current.colors.panel2,
    '--text': current.colors.text, '--muted': current.colors.muted, '--accent': current.colors.accent,
    '--accent2': current.colors.accent2, '--danger': current.colors.danger
  } as CSSProperties), [current]);
  const baseUrl = useMemo(() => {
    const clean = host.trim().replace(/^https?:\/\//, '').replace(/\/+$/, '');
    return clean ? 'http://' + (clean.includes(':') ? clean : clean + ':8765') : '';
  }, [host]);

  const request = useCallback(async (path: string, init: RequestInit = {}, bearer = token, targetBaseUrl = baseUrl) => {
    if (!targetBaseUrl) throw new Error('Informe o IP do computador na rede Wi-Fi.');
    let response: Response;
    try {
      const headers = new Headers(init.headers || {});
      const method = (init.method || (init.body ? 'POST' : 'GET')).toUpperCase();
      const hasBody = init.body !== undefined && init.body !== null;
      if (hasBody && method !== 'GET' && method !== 'HEAD' && !headers.has('Content-Type')) {
        headers.set('Content-Type', 'application/json');
      }
      if (bearer) headers.set('Authorization', 'Bearer ' + bearer);
      response = await fetch(targetBaseUrl + path, { ...init, method, headers });
    } catch (error) {
      if (error instanceof TypeError) throw new Error('Não foi possível alcançar o PC em ' + targetBaseUrl + '. Confirme se o PUBG Deck está aberto no Windows, se a rede Wi-Fi é a mesma e se o Firewall permitiu a porta 8765.');
      throw error;
    }
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.detail || 'Erro HTTP ' + response.status);
    return payload;
  }, [baseUrl, token]);

  const refresh = useCallback(async (bearer = token, targetBaseUrl = baseUrl) => {
    const values = await Promise.all([
      request('/api/v1/deck', {}, bearer, targetBaseUrl),
      request('/api/v1/metrics', {}, bearer, targetBaseUrl),
      request('/api/v1/processes', {}, bearer, targetBaseUrl)
    ]);
    const nextDeck = values[0] as Deck;
    setDeck(nextDeck);
    if (nextDeck.theme in themes) {
      setTheme(nextDeck.theme as ThemeKey);
      localStorage.setItem('deck-theme', nextDeck.theme);
    }
    setMetrics(values[1] as Metrics);
    setGames((values[2] as {games: RunningProcess[]}).games || []);
    setConnected(true);
    const active = nextDeck.profiles.find(p => p.id === profileId) || nextDeck.profiles.find(p => p.id === nextDeck.active_profile_id) || nextDeck.profiles[0];
    if (active) setProfileId(active.id);
    setNotice('');
  }, [request, token, profileId]);

  const connect = async (targetHost = host, targetCode = code) => {
    const cleanHost = targetHost.trim().replace(/^https?:\/\//, '').replace(/\/+$/, '');
    const targetBaseUrl = cleanHost ? 'http://' + (cleanHost.includes(':') ? cleanHost : cleanHost + ':8765') : '';
    setBusy(true); setNotice('Verificando o PC e realizando o pareamento...');
    try {
      await request('/health', {}, '', targetBaseUrl);
      const response = await request('/api/v1/pair', { method: 'POST', body: JSON.stringify({ code: targetCode }) }, '', targetBaseUrl);
      setToken(response.token);
      localStorage.setItem('deck-token', response.token);
      setHost(cleanHost);
      setCode(targetCode);
      localStorage.setItem('deck-host', cleanHost);
      await refresh(response.token, targetBaseUrl);
      setTab('deck');
    } catch (error) {
      setConnected(false);
      setNotice(error instanceof Error ? error.message : 'Não foi possível conectar.');
    } finally { setBusy(false); }
  };

  const scanPairingQr = async () => {
    setBusy(true); setNotice('');
    try {
      const support = await BarcodeScanner.isSupported();
      if (!support.supported) throw new Error('Leitor QR indisponível neste dispositivo.');
      const module = await BarcodeScanner.isGoogleBarcodeScannerModuleAvailable();
      if (!module.available) {
        setNotice('Instalando o leitor de QR Code do Android. Aguarde...');
        let finishInstall: (state: number) => void = () => {};
        const installFinished = new Promise<number>(resolve => { finishInstall = resolve; });
        const listener = await BarcodeScanner.addListener('googleBarcodeScannerModuleInstallProgress', event => {
          setNotice('Preparando leitor de QR Code: ' + Math.round(event.progress ?? 0) + '%');
          if ([3,4,5].includes(event.state)) finishInstall(event.state);
        });
        await BarcodeScanner.installGoogleBarcodeScannerModule();
        const installState = await Promise.race([
          installFinished,
          new Promise<number>(resolve => window.setTimeout(() => resolve(-1), 90000))
        ]);
        await listener.remove();
        if (installState !== 4) throw new Error(installState === -1 ? 'O leitor do Google ainda não terminou de instalar. Conecte o tablet à internet e tente novamente.' : 'Não foi possível instalar o leitor de QR Code do Android.');
      }
      const result = await BarcodeScanner.scan({ formats: [BarcodeFormat.QrCode], autoZoom: true });
      const raw = result.barcodes[0]?.rawValue;
      if (!raw) throw new Error('Nenhum QR Code foi lido.');
      const parsed = new URL(raw);
      const nextHost = parsed.searchParams.get('host') || '';
      const nextCode = parsed.searchParams.get('code') || '';
      const nextPort = parsed.searchParams.get('port') || '8765';
      if (!nextHost || !/^\d{6}$/.test(nextCode)) throw new Error('QR Code do PUBG Deck inválido.');
      setHost(nextHost + (nextPort !== '8765' ? ':' + nextPort : ''));
      setCode(nextCode);
      await connect(nextHost + (nextPort !== '8765' ? ':' + nextPort : ''), nextCode);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Não foi possível ler o QR Code.');
    } finally { setBusy(false); }
  };

  const reconnect = useCallback(async () => {
    if (!token || !host.trim()) return;
    try { await refresh(token); }
    catch (error) {
      setConnected(false);
      setNotice(error instanceof Error ? error.message : 'Conexão perdida.');
    }
  }, [token, host, refresh]);

  useEffect(() => { reconnect(); }, []);
  useEffect(() => {
    if (!connected) return;
    const timer = window.setInterval(() => {
      Promise.all([request('/api/v1/metrics'), request('/api/v1/processes')])
        .then(([nextMetrics, nextProcesses]) => {
          setMetrics(nextMetrics as Metrics);
          setGames((nextProcesses as {games: RunningProcess[]}).games || []);
        })
        .catch(() => setConnected(false));
    }, 2000);
    return () => window.clearInterval(timer);
  }, [connected, request]);


  // Persistent authenticated channel: commands reuse one TCP/WebSocket connection.
  useEffect(() => {
    if (!connected || !token || !host.trim()) return;
    const clean = host.trim().replace(/^https?:\\/\\//, '').replace(/\\/+$/, '');
    const wsUrl = 'ws://' + (clean.includes(':') ? clean : clean + ':8765') + '/ws?token=' + encodeURIComponent(token);
    const socket = new WebSocket(wsUrl);
    socketRef.current = socket;
    socket.onmessage = event => {
      try {
        const message = JSON.parse(String(event.data));
        if (message.type === 'result' || message.type === 'error') {
          const pending = pendingRef.current.get(String(message.request_id));
          if (!pending) return;
          pendingRef.current.delete(String(message.request_id));
          if (message.type === 'error') pending.reject(new Error(message.detail || 'Falha ao executar comando.'));
          else pending.resolve(message.result || {});
        }
      } catch { /* Ignore malformed frames without breaking the live channel. */ }
    };
    socket.onclose = () => {
      if (socketRef.current === socket) socketRef.current = null;
      for (const [id, pending] of pendingRef.current) {
        pending.reject(new Error('Canal em tempo real desconectado.'));
        pendingRef.current.delete(id);
      }
    };
    return () => {
      if (socketRef.current === socket) socketRef.current = null;
      socket.close();
    };
  }, [connected, token, host]);

  const profile = deck?.profiles.find(p => p.id === profileId) || deck?.profiles[0];
  const page = profile?.pages[pageIndex] || profile?.pages[0];
  const doAction = async (button: DeckButton) => {
    if (!button.enabled || !connected) return;
    if (button.action.type === 'navigate_page') {
      const pageId = String(button.action.parameters.page_id || '');
      const next = profile?.pages.findIndex(p => p.id === pageId);
      if (next !== undefined && next >= 0) setPageIndex(next);
      return;
    }
    setBusy(true); setNotice('');
    try {
      let result: any;
      const socket = socketRef.current;
      if (socket && socket.readyState === WebSocket.OPEN) {
        const requestId = String(++requestSequence.current) + '-' + Date.now();
        result = await new Promise((resolve, reject) => {
          const timeout = window.setTimeout(() => {
            pendingRef.current.delete(requestId);
            reject(new Error('O PC não confirmou o comando pelo canal em tempo real.'));
          }, 5000);
          pendingRef.current.set(requestId, {
            resolve: value => { window.clearTimeout(timeout); resolve(value); },
            reject: error => { window.clearTimeout(timeout); reject(error); }
          });
          socket.send(JSON.stringify({ type: 'execute', request_id: requestId, button_id: button.id, action: button.action }));
        });
      } else {
        result = await request('/api/v1/actions/execute', {
          method: 'POST',
          body: JSON.stringify({ button_id: button.id, action: button.action })
        });
      }
      setNotice(result.message || 'Comando enviado ao PC.');
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Falha ao executar o comando.');
    } finally { setBusy(false); }
  };

  const nav = [
    { id: 'deck' as const, label: 'Deck', icon: Gamepad2 },
    { id: 'dashboard' as const, label: 'Painel', icon: Gauge },
    { id: 'settings' as const, label: 'Ajustes', icon: Settings2 }
  ];

  return <main className="app" style={css}>
    <header className="topbar">
      <div className="brand"><div className="brand-mark"><Gamepad2 size={22}/></div><div><strong>PUBG DECK</strong><small>PC COMMAND CENTER</small></div></div>
      <div className={connected ? 'connection online' : 'connection'}><span className="pulse"/><span>{connected ? 'CONECTADO • ' + (metrics?.host || 'PC') : 'DESCONECTADO'}</span></div>
    </header>
    <section className="hero"><div className="eyebrow">BATTLE STATION / LOCAL NETWORK</div><h1>{tab === 'deck' ? (profile?.name || 'SEU DECK') : tab === 'dashboard' ? 'CENTRAL DE COMANDO' : 'AJUSTES'}</h1><p>{connected ? 'Layout sincronizado com o editor Windows.' : 'Conecte ao agente Windows para carregar seu deck.'}</p></section>
    <nav className="nav">{nav.map(item => { const Icon = item.icon; return <button key={item.id} className={tab === item.id ? 'nav-item active' : 'nav-item'} onClick={() => setTab(item.id)}><Icon size={18}/><span>{item.label}</span></button>; })}</nav>

    {tab === 'deck' && <section className="content">
      {!connected || !page ? <div className="panel empty"><Wifi size={30}/><h3>Seu deck está aguardando o PC</h3><p>Conecte diretamente ao computador pela rede local.</p><button className="primary" disabled={busy} onClick={scanPairingQr}>CONECTAR PELO QR CODE DO PC</button><button className="secondary" onClick={() => setTab('settings')}>CONECTAR POR IP E PIN</button></div> : <>
        <div className="deck-toolbar">
          <select value={profile?.id || ''} onChange={e => { setProfileId(e.target.value); setPageIndex(0); }} aria-label="Perfil">{deck?.profiles.map(p => <option value={p.id} key={p.id}>{p.name}</option>)}</select>
          <span className="revision">REV. {deck?.revision}</span>
          <button className="icon-button" onClick={() => refresh()} title="Atualizar layout"><RefreshCw size={16}/></button>
        </div>
        {profile && profile.pages.length > 1 && <div className="page-tabs"><button className="icon-button" onClick={() => setPageIndex(i => Math.max(0, i-1))} disabled={pageIndex===0}><ChevronLeft size={16}/></button>{profile.pages.map((p,i)=><button key={p.id} className={i===pageIndex?'page-tab active':'page-tab'} onClick={()=>setPageIndex(i)}>{p.name}</button>)}<button className="icon-button" onClick={() => setPageIndex(i => Math.min(profile.pages.length-1, i+1))} disabled={pageIndex>=profile.pages.length-1}><ChevronRight size={16}/></button></div>}
        <div className="deck-grid" style={{gridTemplateColumns:'repeat(' + page.columns + ', minmax(0, 1fr))',gridTemplateRows:'repeat(' + page.rows + ', minmax(52px, 1fr))', aspectRatio:page.columns + ' / ' + page.rows}}>
          {page.buttons.map(button => { const ButtonIcon = button.style.icon ? buttonIcons[button.style.icon] : undefined; return <button key={button.id} disabled={!button.enabled || busy} className="deck-button" onClick={() => doAction(button)} style={{gridColumn:(button.x+1) + ' / span ' + button.width,gridRow:(button.y+1) + ' / span ' + button.height,background:button.style.background,color:button.style.foreground,borderColor:button.style.border,borderWidth:button.style.border_width,borderRadius:button.style.radius,fontSize:'clamp(9px, ' + button.style.font_size + 'px, 20px)'}}>
            {button.style.image && <img src={button.style.image} alt="" />}
            {ButtonIcon && <ButtonIcon size={24}/>}
            <span>{button.label}</span>
            <small>{button.action.type.replace(/_/g,' ').toUpperCase()}</small>
          </button>; })}
        </div>
        {notice && <p className="notice" role="status">{notice}</p>}
      </>}
    </section>}

    {tab === 'dashboard' && <section className="content">
      <div className="section-title"><span>MONITORAMENTO</span><small>{connected ? 'ATUALIZAÇÃO AUTOMÁTICA' : 'AGUARDANDO CONEXÃO'}</small></div>
      <div className="panel wide">
        <div className="panel-heading"><span>PERSONALIZAR PAINEL</span><Settings2 size={18}/></div>
        <p>Escolha quais indicadores quer acompanhar no tablet. Sua seleção fica salva neste dispositivo.</p>
        <div className="metric-picker">{metricOptions.map(key => {
          const labels: Record<string,string> = {cpu:'Uso da CPU',gpu:'Uso da GPU',ram:'Memória RAM',gpu_temp:'Temperatura GPU',cpu_temp:'Temperatura CPU',gpu_memory:'VRAM',gpu_power:'Potência GPU',fps:'FPS do jogo',frametime:'Tempo de quadro',disk:'Disco do sistema',download:'Download da rede',upload:'Upload da rede',cpu_clock:'Clock da CPU',gpu_clock:'Clock da GPU',fan:'Ventoinha'};
          const active = selectedMetrics.includes(key);
          return <button key={key} className={active ? 'metric-chip active' : 'metric-chip'} onClick={() => setSelectedMetrics(old => {
            const next = active ? old.filter(x => x !== key) : [...old, key];
            localStorage.setItem('deck-metrics', JSON.stringify(next));
            return next;
          })}>{active ? '✓ ' : '+ '}{labels[key]}</button>;
        })}</div>
      </div>
      <div className="metric-grid">
        {selectedMetrics.map(key => {
          const cpu = metrics?.cpu, gpu = metrics?.gpu, mem = metrics?.memory, game = metrics?.gaming;
          const sensor = (pattern:RegExp) => metrics?.sensors?.find(item => pattern.test((item.name+' '+item.hardware+' '+item.sensor_type).toLowerCase()));
          const cpuClock = metrics?.sensors?.find(item => /clock/i.test(item.sensor_type) && /cpu|processor|ryzen|intel/i.test(item.hardware+' '+item.name));
          const gpuClock = metrics?.sensors?.find(item => /clock/i.test(item.sensor_type) && /gpu|graphics|nvidia|radeon|amd/i.test(item.hardware+' '+item.name));
          const fan = sensor(/fan|ventoinha/);
          const gpuPower = sensor(/gpu.*power|power.*gpu|board power/);
          const items: Record<string,{label:string,value:string,unit:string,detail:string,percent?:number,icon:React.ReactNode}> = {
            cpu:{label:'CPU',value:cpu ? cpu.usage_percent.toFixed(0) : '--',unit:'%',detail:'Uso do processador',percent:cpu?.usage_percent,icon:<Cpu/>},
            gpu:{label:'GPU',value:gpu?.available ? (gpu.usage_percent?.toFixed(0) || '--') : '--',unit:'%',detail:gpu?.name || 'Telemetria NVIDIA indisponível',percent:gpu?.usage_percent,icon:<Zap/>},
            ram:{label:'RAM',value:mem ? (mem.used_bytes/1024**3).toFixed(1) : '--',unit:'GB',detail:mem ? mem.usage_percent.toFixed(0)+'% em uso' : 'Memória do PC',percent:mem?.usage_percent,icon:<Activity/>},
            gpu_temp:{label:'TEMP. GPU',value:((gpu?.temperature_c ?? metrics?.temperatures.gpu_c) != null) ? (gpu?.temperature_c ?? metrics?.temperatures.gpu_c)!.toFixed(0) : '--',unit:'°C',detail:'Temperatura da placa de vídeo',icon:<Gauge/>},
            cpu_temp:{label:'TEMP. CPU',value:cpu?.temperature_c !== undefined ? cpu.temperature_c.toFixed(0) : '--',unit:'°C',detail:'Disponível com LibreHardwareMonitor e sensor compatível',icon:<Cpu/>},
            gpu_memory:{label:'VRAM',value:gpu?.available && gpu.memory_used_mb !== undefined ? (gpu.memory_used_mb/1024).toFixed(1) : '--',unit:'GB',detail:gpu?.available && gpu.memory_total_mb ? 'de '+(gpu.memory_total_mb/1024).toFixed(1)+' GB' : 'Memória de vídeo',icon:<HardDrive/>},
            gpu_power:{label:'POTÊNCIA GPU',value:gpuPower ? gpuPower.value.toFixed(0) : '--',unit:'W',detail:gpuPower?.name || 'Sensor de potência requer LibreHardwareMonitor',icon:<Zap/>},
            fps:{label:'FPS',value:game?.available && game.fps !== undefined ? game.fps.toFixed(0) : '--',unit:'FPS',detail:game?.process_name || game?.reason || 'Aguardando telemetria do jogo',icon:<Gamepad2/>},
            frametime:{label:'FRAME TIME',value:game?.available && game.frametime_ms !== undefined ? game.frametime_ms.toFixed(1) : '--',unit:'ms',detail:game?.process_name || 'Tempo médio por quadro',icon:<Activity/>},
            disk:{label:'DISCO',value:metrics?.disk ? (metrics.disk.free_bytes/1024**3).toFixed(0) : '--',unit:'GB livres',detail:metrics?.disk ? metrics.disk.usage_percent.toFixed(0)+'% ocupado' : 'Disco do Windows',percent:metrics?.disk?.usage_percent,icon:<HardDrive/>},
            download:{label:'DOWNLOAD',value:metrics?.network ? (metrics.network.download_bytes_sec*8/1000000).toFixed(1) : '--',unit:'Mbps',detail:'Tráfego de rede recebido',icon:<Wifi/>},
            upload:{label:'UPLOAD',value:metrics?.network ? (metrics.network.upload_bytes_sec*8/1000000).toFixed(1) : '--',unit:'Mbps',detail:'Tráfego de rede enviado',icon:<Wifi/>},
            cpu_clock:{label:'CLOCK CPU',value:cpuClock ? (cpuClock.value/1000).toFixed(2) : '--',unit:'GHz',detail:cpuClock?.name || 'Sensor de clock requer LibreHardwareMonitor',icon:<Cpu/>},
            gpu_clock:{label:'CLOCK GPU',value:gpuClock ? gpuClock.value.toFixed(0) : '--',unit:'MHz',detail:gpuClock?.name || 'Sensor de clock requer LibreHardwareMonitor',icon:<Zap/>},
            fan:{label:'VENTOINHA',value:fan ? fan.value.toFixed(0) : '--',unit:'RPM',detail:fan?.name || 'Sensor requer LibreHardwareMonitor',icon:<Activity/>}
          };
          const item=items[key]; return item ? <Metric key={key} {...item}/> : null;
        })}
      </div>
      <div className="panel wide"><div className="panel-heading"><span>JOGOS DETECTADOS</span><Gamepad2 size={18}/></div>
        {games.length ? <div style={{display:'grid',gap:8,marginTop:12}}>{games.map(game => <div key={game.name} style={{display:'flex',justifyContent:'space-between',gap:12,alignItems:'center'}}><strong>{game.name.replace(/\.exe$/i,'')}</strong><small style={{color:'var(--accent2)'}}>EM EXECUÇÃO</small></div>)}</div> : <p>Nenhum jogo reconhecido está aberto. O PUBG Deck verifica os processos em execução e mostra os jogos compatíveis aqui.</p>}
      </div>
      <div className="panel wide"><div className="panel-heading"><span>STATUS DO PC</span><Monitor size={18}/></div><p>{connected ? 'Conectado a ' + metrics?.host + '. Os indicadores são atualizados automaticamente.' : 'Conecte o tablet ao agente Windows na mesma rede Wi-Fi.'}</p></div>
    </section>}

    {tab === 'settings' && <section className="content">
      <div className="section-title"><span>CONEXÃO COM O WINDOWS</span><small>MESMA REDE WI-FI</small></div>
      <div className="panel connection-panel">
        <button className="primary" disabled={busy} onClick={scanPairingQr}>📷 LER QR CODE DO PC E CONECTAR</button>
        <p>Abra o editor no Windows. O QR Code faz o pareamento direto pela rede local, sem busca automática.</p>
        <label>IP do computador (preenchido pelo QR Code)</label><input value={host} onChange={e => setHost(e.target.value)} placeholder="192.168.0.20" autoCapitalize="none"/>
        <label>PIN de pareamento exibido no editor Windows</label><input value={code} onChange={e => setCode(e.target.value.replace(/\D/g,'').slice(0,6))} placeholder="000000" inputMode="numeric" maxLength={6}/>
        <button className="primary" disabled={busy || code.length !== 6 || !host.trim()} onClick={() => connect()}>{busy ? 'CONECTANDO...' : 'PAREAR E SINCRONIZAR'}</button>
        {connected && <button className="secondary" onClick={() => {setConnected(false);setToken('');setDeck(null);localStorage.removeItem('deck-token');}}>DESCONECTAR DISPOSITIVO</button>}
        {notice && <p className="notice">{notice}</p>}
      </div>
      <div className="panel safety"><LockKeyhole size={18}/><p>O PIN autoriza o pareamento. Depois disso, o aplicativo usa um token local. Os comandos só são aceitos se o botão e a ação coincidirem com o layout salvo no Windows.</p></div>
    </section>}
    <footer><span>PUBG DECK</span><span>LOCAL • PRIVATE • GAMING</span></footer>
  </main>;
}

function Metric({icon,label,value,unit,detail,percent}:{icon:React.ReactNode,label:string,value:string,unit:string,detail:string,percent?:number}) {
  return <article className="metric"><div className="metric-head">{icon}<span>{label}</span><i/></div><div className="metric-value">{value}<small>{unit}</small></div><p>{detail}</p><div className="meter"><i style={{width:Math.max(0,Math.min(100,percent || 0)) + '%'}}/></div></article>;
}
