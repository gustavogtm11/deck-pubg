export const themes = {
  pubg: {
    label: 'PUBG Tactical',
    description: 'HUD tático em grafite, areia e laranja',
    colors: { bg: '#111315', panel: '#1B2024', panel2: '#252C30', text: '#F3F0E8', muted: '#9AA3A7', accent: '#D9A441', accent2: '#F07832', danger: '#E05252' }
  },
  cyber: {
    label: 'Cyber Neon',
    description: 'Ciano elétrico e azul profundo',
    colors: { bg: '#080D18', panel: '#111B2B', panel2: '#18283D', text: '#EAF7FF', muted: '#8CA6BB', accent: '#00D9FF', accent2: '#647BFF', danger: '#FF5577' }
  },
  toxic: {
    label: 'Toxic Green',
    description: 'Verde terminal e fosforescente',
    colors: { bg: '#0B120E', panel: '#142019', panel2: '#1D2B22', text: '#E9F8EC', muted: '#91AA98', accent: '#73F59A', accent2: '#C8FF5A', danger: '#FF6262' }
  },
  violet: {
    label: 'Violet Pulse',
    description: 'Roxo profundo e magenta',
    colors: { bg: '#100B1B', panel: '#1C142B', panel2: '#2B1D40', text: '#F6EEFF', muted: '#B2A2C7', accent: '#A78BFA', accent2: '#F472B6', danger: '#FB6262' }
  },
  light: {
    label: 'Clean Light',
    description: 'Tema claro com contraste alto',
    colors: { bg: '#F3F4F6', panel: '#FFFFFF', panel2: '#E7E9ED', text: '#20242A', muted: '#68717C', accent: '#C66A24', accent2: '#236E9A', danger: '#C83F3F' }
  }
} as const;

export type ThemeKey = keyof typeof themes;
