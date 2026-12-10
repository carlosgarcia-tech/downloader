# Design System · Dark Liquid Glass (Commons)

Guía compacta para crear UI nueva con este estilo. Valores extraídos de
`commons-marketplace-client` (Next.js 16 + React 19 + Tailwind v4 + framer-motion).
Solo incluye el sistema vigente; los tokens rotos y el estilo legado se excluyeron.

## 1. Carácter

- Base carbón casi negro (`#030305`), **blobs líquidos** desenfocados detrás y **grano fílmico** al 3 %.
- Contenedores de **vidrio esmerilado**: fondo translúcido + `backdrop-filter` + borde de 1px blanco al 6 % + sombra profunda + brillo interno superior.
- **Acromático por decisión**: el "acento" es casi blanco (`#f1f5f9`). El color solo aparece en estados (verde, ámbar, rojo).
- Jerarquía por **luminosidad y peso**, no por color. Titulares en degradado blanco→slate.
- Tipografía: **Inter** (todo lo legible) + **IBM Plex Mono** (precios, SKUs, etiquetas de sistema).
- Solo tema oscuro. Mobile-first. Movimiento suave con un único easing.

## 2. Setup (Tailwind v4, sin `tailwind.config`)

```tsx
// layout raíz (Next.js)
import { Inter, IBM_Plex_Mono } from 'next/font/google';
const inter = Inter({ weight: ['300','400','500','600','700','800'], subsets: ['latin'], variable: '--font-body' });
const mono  = IBM_Plex_Mono({ weight: ['400','500','600'], subsets: ['latin'], variable: '--font-mono' });

<html lang="es" className={`${inter.variable} ${mono.variable} h-full antialiased`}>
  <body>
    <div className="liquid-bg" aria-hidden>
      <div className="blob blob-1" /><div className="blob blob-2" /><div className="blob blob-3" />
    </div>
    <main className="relative z-10">{children}</main>
  </body>
</html>
```

Capas z-index: blobs `0` · contenido `z-10` · navbar `z-50` · grano `9999` (con `pointer-events: none`).
Cargar Inter con el peso **700** (el sistema lo usa en `h2`; el original no lo cargaba).

## 3. Tokens

### Color

| Rol | Token | Valor |
| --- | --- | --- |
| Fondo | `--background` | `#030305` |
| Superficie opaca | `--surface` / `--surface-raised` | `#14161c` / `#1a1d25` |
| Plato bajo imágenes | `--plate` | `#0b0d11` |
| Texto primario | `--foreground` | `#f1f5f9` |
| Texto secundario | `--text-secondary` | `#94a3b8` |
| Texto atenuado / placeholder | `--text-muted` | `#64748b` |
| Etiquetas de formulario | `--text-label` | `#aab6cb` |
| Texto neutro de badge | `--text-soft` | `#cbd5e1` |
| Acción (acromática) | `--primary` / `--primary-hover` | `#f1f5f9` / `#ffffff` |
| Anillo de foco / activo | `--primary-ghost` | `rgba(255,255,255,0.08)` |
| Acento frío secundario | `--secondary` | `#c7d2ea` |
| Éxito | `--success` / `--success-bg` | `#4ade80` / `rgba(74,222,128,0.1)` |
| Aviso | `--warning` / `--warning-bg` | `#fbbf24` / `rgba(251,191,36,0.1)` |
| Error | `--danger` / `--danger-bg` | `#f87171` / `rgba(248,113,113,0.1)` |
| Blobs | `--blob-1/2/3` | `#1a1c23` / `#22252e` / `#2d303b` |

### Vidrio

| Token | Valor |
| --- | --- |
| `--glass-bg` | `rgba(20, 22, 28, 0.4)` |
| `--glass-blur` | `24px` |
| `--glass-border` | `rgba(255, 255, 255, 0.06)` |
| `--glass-border-strong` | `rgba(255, 255, 255, 0.12)` (hover/focus) |
| `--glass-shadow` | `0 20px 40px -10px rgba(0, 0, 0, 0.8)` |
| `--glass-inset` | `inset 0 1px 0 rgba(255, 255, 255, 0.05)` |

### Radios, movimiento

| Uso | Valor |
| --- | --- |
| Controles, botones, nav (`--radius-btn`) | `1rem` |
| Tarjeta de contenido (`--radius-card`) | `1.75rem` |
| Panel de datos | `2rem` |
| Panel protagonista (`--radius-panel`) | `2.5rem` |
| Píldoras, badges | `999px` / `rounded-full` |
| Easing firma (`--ease-out-expo`) | `cubic-bezier(0.16, 1, 0.3, 1)` |
| Duraciones | `150ms` (borde/foco) · `300ms` (transform/sombra) · `500ms` (entrada/zoom) |

### Tipografía

| Nivel | Estilo |
| --- | --- |
| Hero H1 | `text-5xl md:text-7xl font-extrabold`, `weight 800`, `tracking -0.025em`, `line-height 1.05` |
| H1 de página | `text-4xl md:text-5xl lg:text-6xl` (listados) · `text-2xl md:text-3xl` (detalle) |
| H2 | `text-2xl md:text-3xl`, `weight 700`, `tracking -0.025em` |
| H3 | `weight 600`, `tracking -0.015em` |
| Subtítulo | `text-base md:text-lg font-light`, `--text-secondary` |
| Cuerpo | `text-sm`; atenuado `text-sm font-light` |
| Eyebrow | `text-xs font-medium tracking-[0.15em] uppercase`, `--text-secondary` |
| Micro-etiqueta | `font-mono text-[10px]–[12px] uppercase tracking-wider` |
| Precio / datos | `font-mono font-semibold text-white` (`text-lg`; detalle `text-2xl`) |
| Cifras de KPI | `2rem`, `weight 300`, `tracking -0.025em`, `tabular-nums` |

Titular en degradado: `.headline-gradient` (ver §4).

## 4. Núcleo CSS (copiable)

```css
@import "tailwindcss";

:root {
  --background:#030305; --foreground:#f1f5f9; --surface:#14161c; --surface-raised:#1a1d25; --plate:#0b0d11;
  --text-secondary:#94a3b8; --text-muted:#64748b; --text-label:#aab6cb; --text-soft:#cbd5e1;
  --primary:#f1f5f9; --primary-hover:#ffffff; --primary-ghost:rgba(255,255,255,0.08); --secondary:#c7d2ea;
  --success:#4ade80; --success-bg:rgba(74,222,128,0.1);
  --warning:#fbbf24; --warning-bg:rgba(251,191,36,0.1);
  --danger:#f87171;  --danger-bg:rgba(248,113,113,0.1);
  --blob-1:#1a1c23; --blob-2:#22252e; --blob-3:#2d303b;

  --glass-bg:rgba(20,22,28,0.4); --glass-blur:24px;
  --glass-border:rgba(255,255,255,0.06); --glass-border-strong:rgba(255,255,255,0.12);
  --glass-shadow:0 20px 40px -10px rgba(0,0,0,0.8);
  --glass-inset:inset 0 1px 0 rgba(255,255,255,0.05);

  --radius-btn:1rem; --radius-card:1.75rem; --radius-panel:2.5rem;
  --ease-out-expo:cubic-bezier(0.16,1,0.3,1);
  --duration-fast:150ms; --duration-normal:300ms; --duration-slow:500ms;
}

@theme inline {
  --color-background:var(--background); --color-foreground:var(--foreground);
  --color-surface:var(--surface); --color-primary:var(--primary); --color-primary-ghost:var(--primary-ghost);
  --color-success:var(--success); --color-success-bg:var(--success-bg);
  --color-warning:var(--warning); --color-warning-bg:var(--warning-bg);
  --color-danger:var(--danger);   --color-danger-bg:var(--danger-bg);
  --font-sans:var(--font-body);   /* --font-mono ya lo inyecta next/font; no re-declarar */
}

body {
  background:var(--background); color:var(--foreground); font-family:var(--font-body), system-ui, sans-serif;
  -webkit-font-smoothing:antialiased; -moz-osx-font-smoothing:grayscale;
}

/* Atmósfera */
.liquid-bg { position:fixed; inset:0; z-index:0; pointer-events:none; overflow:hidden; }
.liquid-bg .blob { position:absolute; border-radius:50%; filter:blur(100px); will-change:transform; }
.blob-1 { top:-10%; left:-8%;    width:44vw; height:44vw; background:radial-gradient(circle,var(--blob-1) 0%,transparent 70%); animation:float1 22s ease-in-out infinite; }
.blob-2 { bottom:-12%; right:-10%; width:40vw; height:40vw; background:radial-gradient(circle,var(--blob-2) 0%,transparent 70%); animation:float2 25s ease-in-out infinite; }
.blob-3 { top:40%; left:35%;     width:30vw; height:30vw; background:radial-gradient(circle,var(--blob-3) 0%,transparent 70%); animation:float3 20s ease-in-out infinite; }
@keyframes float1 { 0%,100%{transform:translate(0,0) scale(1)} 50%{transform:translate(6vw,4vh) scale(1.08)} }
@keyframes float2 { 0%,100%{transform:translate(0,0) scale(1)} 50%{transform:translate(-5vw,-6vh) scale(1.05)} }
@keyframes float3 { 0%,100%{transform:translate(0,0) scale(1)} 50%{transform:translate(4vw,-5vh) scale(0.92)} }

body::before { /* grano fílmico */
  content:''; position:fixed; inset:0; z-index:9999; pointer-events:none; opacity:0.03;
  background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noiseFilter'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noiseFilter)'/%3E%3C/svg%3E");
  background-repeat:repeat; background-size:256px 256px;
}

/* Materiales */
.glass {
  background:var(--glass-bg); -webkit-backdrop-filter:blur(var(--glass-blur)); backdrop-filter:blur(var(--glass-blur));
  border:1px solid var(--glass-border); border-radius:var(--radius-btn);
  box-shadow:var(--glass-shadow), var(--glass-inset);
}
.glass-nav {
  background:linear-gradient(180deg, rgba(15,17,21,0.6), rgba(10,12,15,0.4));
  -webkit-backdrop-filter:blur(16px); backdrop-filter:blur(16px);
  border:1px solid var(--glass-border); border-radius:var(--radius-btn);
  box-shadow:var(--glass-shadow), var(--glass-inset);
}
.glass-strong { /* dropdowns, overlays */
  background:rgba(15,17,21,0.6); -webkit-backdrop-filter:blur(16px); backdrop-filter:blur(16px);
  border:1px solid var(--glass-border); border-radius:var(--radius-btn);
  box-shadow:var(--glass-shadow), var(--glass-inset);
}
.glass-chip { /* píldoras, iconos, botón fantasma; el radio lo pone quien lo usa */
  background:rgba(255,255,255,0.04); -webkit-backdrop-filter:blur(12px); backdrop-filter:blur(12px);
  border:1px solid var(--glass-border); box-shadow:inset 0 1px 0 rgba(255,255,255,0.05);
}
.industrial-card { /* tarjeta de contenido */
  background:var(--glass-bg); -webkit-backdrop-filter:blur(var(--glass-blur)); backdrop-filter:blur(var(--glass-blur));
  border:1px solid var(--glass-border); border-radius:var(--radius-card);
  box-shadow:var(--glass-shadow), var(--glass-inset);
  transition:transform var(--duration-normal) var(--ease-out-expo),
             border-color var(--duration-fast) ease,
             box-shadow var(--duration-normal) var(--ease-out-expo);
}
.industrial-card:hover { border-color:var(--glass-border-strong); }
.panel { border-radius:var(--radius-panel); }       /* usar como: glass panel */

/* Tipografía */
.headline-gradient {
  background:linear-gradient(180deg,#ffffff 0%,#e2e8f0 45%,#64748b 100%);
  -webkit-background-clip:text; background-clip:text; color:transparent;
}
h1,.h1 { font-weight:800; letter-spacing:-0.025em; line-height:1.05; }
h2,.h2 { font-weight:700; letter-spacing:-0.025em; }
h3,.h3 { font-weight:600; letter-spacing:-0.015em; }

/* Controles */
input[type="text"], input[type="email"], input[type="password"], input[type="search"], input[type="number"], textarea, select {
  color:var(--foreground); background-color:rgba(255,255,255,0.05);
  border:1px solid var(--glass-border); border-radius:1rem; padding:0.5rem 1rem; font-family:var(--font-body);
  transition:border-color var(--duration-fast) ease, box-shadow var(--duration-fast) ease, background-color var(--duration-fast) ease;
}
input:focus, textarea:focus, select:focus {
  outline:none; border-color:var(--glass-border-strong);
  box-shadow:0 0 0 3px var(--primary-ghost), var(--glass-inset); background-color:rgba(255,255,255,0.08);
}
input::placeholder, textarea::placeholder { color:var(--text-muted); }

/* Interacción */
.press { transition:transform 100ms ease-out; }
.press:active { transform:scale(0.97); }
@keyframes fadeInUp { from{opacity:0; transform:translateY(20px)} to{opacity:1; transform:translateY(0)} }
.stagger-child > * { opacity:0; animation:fadeInUp var(--duration-slow) var(--ease-out-expo) forwards; }
.stagger-child > *:nth-child(1){animation-delay:0ms} .stagger-child > *:nth-child(2){animation-delay:90ms}
.stagger-child > *:nth-child(3){animation-delay:180ms} .stagger-child > *:nth-child(4){animation-delay:270ms}
.stagger-child > *:nth-child(5){animation-delay:360ms} .stagger-child > *:nth-child(6){animation-delay:450ms}
.stagger-child > *:nth-child(7){animation-delay:540ms} .stagger-child > *:nth-child(8){animation-delay:630ms}

/* Preferencias del usuario (obligatorias en todo componente nuevo) */
@media (prefers-reduced-motion: reduce) {
  *,*::before,*::after { animation-duration:0.01ms !important; animation-delay:0ms !important; transition-duration:0.01ms !important; }
  .liquid-bg .blob { animation:none; }
  .industrial-card:hover { transform:none; }
  body::before { display:none; }
}
@media (prefers-reduced-transparency: reduce) {
  .glass,.glass-nav,.glass-strong,.industrial-card { background:var(--surface); -webkit-backdrop-filter:none; backdrop-filter:none; }
  .glass-chip { background:#14161c; -webkit-backdrop-filter:none; backdrop-filter:none; }
  .liquid-bg .blob { display:none; }
}
```

## 5. Componentes (clases Tailwind reales)

**Layout de página**: `mx-auto max-w-7xl px-4 sm:px-6 lg:px-8`. Hero `max-w-4xl py-24 sm:py-32`. Formularios `max-w-2xl`; login `max-w-md`; 404 `max-w-lg`. Grid de producto `gap-6`, `1 → 2 (sm) → 3 (lg) → 4 (xl)`.

**Navbar**: `<header class="sticky top-4 z-50 px-4 sm:px-6 lg:px-8"><nav class="glass-nav max-w-7xl mx-auto rounded-2xl">` con altura `h-16`. Enlaces `text-[13px] font-medium rounded-xl hover:bg-white/[0.06]`, color `--text-secondary` → `#f1f5f9` en hover. Menú móvil con framer-motion `{ duration: 0.25, ease: [0.16, 1, 0.3, 1] }`.

**Footer**: `glass-nav mx-auto max-w-7xl rounded-2xl px-6 py-6`, textos `text-xs`.

**Tarjeta de contenido**: `industrial-card hover:-translate-y-1 overflow-hidden`. Imágenes sobre un plato `bg-[var(--plate)]` con `aspect-ratio 4/3`, `object-contain p-6`, nunca a sangre; zoom `group-hover:scale-[1.06] duration-500` con `--ease-out-expo`. Radio superior del plato = radio de la tarjeta menos 1px (`rounded-t-[27px]`).

**Panel protagonista**: `glass panel px-8 py-14 text-center max-w-4xl mx-auto`.

**Botones** (base: `inline-flex items-center justify-center gap-2 font-medium transition-all duration-200 press focus:outline-none focus:ring-2 focus:ring-primary-ghost disabled:opacity-50 disabled:pointer-events-none rounded-2xl`; tamaños `sm px-3 py-1.5 text-xs` · `md px-5 py-2.5 text-sm` · `lg px-8 py-3.5 text-base`):

| Variante | Clases |
| --- | --- |
| `primary` (vidrio) | `bg-white/[0.12] backdrop-blur-xl border border-white/[0.12] text-white shadow-[0_14px_28px_-10px_rgba(0,0,0,0.7),inset_0_1px_0_rgba(255,255,255,0.1)] hover:-translate-y-1 hover:bg-white/[0.18] hover:shadow-[0_20px_36px_-12px_rgba(0,0,0,0.8),inset_0_1px_0_rgba(255,255,255,0.15)]` |
| `primary` (sólido, recomendado para CTA) | `bg-[var(--primary)] text-[#0b0d11] hover:bg-white hover:-translate-y-1` (patrón de contraste ya usado en el avatar de iniciales) |
| `secondary` | `glass text-foreground hover:-translate-y-1 hover:border-white/20 hover:text-white` |
| `outline` | `glass-chip rounded-2xl text-[var(--text-secondary)] hover:bg-white/[0.08] hover:text-[var(--primary)]` |
| `ghost` | `bg-transparent text-[var(--text-secondary)] hover:text-[var(--primary)] hover:bg-white/5` |
| `danger` | `bg-[var(--danger-bg)] text-[var(--danger)] border border-[var(--danger)]/30 backdrop-blur-xl hover:-translate-y-1 hover:shadow-[0_14px_28px_-10px_rgba(248,113,113,0.25)]` |

**Input** (kit): `block w-full rounded-2xl bg-white/5 border border-[var(--glass-border)] px-3 py-2.5 text-sm text-foreground placeholder:text-[var(--text-muted)] focus:border-[var(--glass-border-strong)] focus:shadow-[0_0_0_3px_var(--primary-ghost)] focus:outline-none focus:bg-white/10 disabled:opacity-50`.
Etiqueta `block text-xs font-medium tracking-wide text-[var(--text-label)]`; error `text-xs font-medium text-danger`, borde `border-danger`, con `aria-invalid` + `aria-describedby`; contador `text-right text-[11px] text-[var(--text-muted)]`.

**Badge**: `inline-flex items-center px-2.5 py-0.5 font-mono text-[11px] tracking-wide rounded-full glass-chip`. Estados: `text-[var(--success)] bg-[var(--success-bg)] border border-[var(--success)]/25` (igual para `warning` y `danger`).

**Chip / píldora**: `glass-chip press rounded-full pl-2 pr-4 py-1.5 flex items-center gap-2 hover:border-white/20`.

**Card genérica**: `glass rounded-2xl overflow-hidden`; header/footer `px-5 py-4 border-b border-[var(--glass-border)] bg-white/[0.03]`; contenido `p-5`.

**Skeleton**: `rounded-xl` con `linear-gradient(90deg,#14161c 25%,#1c1f27 50%,#14161c 75%)`, `background-size 200% 100%`, animación `shimmer 1.5s ease-in-out infinite`.

**Loading / 404**: `glass soft-pulse rounded-3xl p-10` (loading, `max-w-sm`); `glass panel` + ilustración SVG + `headline-gradient` (404).

**Spotlight de panel (opcional, estilo admin)**: panel `position:relative; overflow:hidden; border-radius:2rem`, con `::before` de `radial-gradient(280px circle at var(--mx,50%) var(--my,0%), rgba(255,255,255,0.08), transparent 70%)` que aparece al hover (`opacity .3s`); `--mx/--my` se actualizan en `pointermove`. Variante `--lift`: `translateY(-4px)` en hover.

**Iconos**: SVG a mano, lienzo 24×24, `stroke="currentColor"`, `strokeWidth` 1.6–2, `aria-hidden`; tamaños 14–22px. Sin librería de iconos.

## 6. Movimiento

- Un solo easing: `cubic-bezier(0.16, 1, 0.3, 1)`. Hover de elevación `-translate-y-1`; press `scale(0.97)` a `100ms`.
- Entrada escalonada: `fadeInUp` (20px → 0), 80–90 ms entre hijos.
- Flechas `→` que avanzan con `group-hover:translate-x-1`; logo `scale(1.05)` + `drop-shadow(0 0 12px rgba(255,255,255,0.25))`.
- Blobs: flotan 20–25 s; se desactivan con `prefers-reduced-motion`.

## 7. Reglas para componentes nuevos

**Haz**

- Empieza por el fondo (`#030305` + blobs + grano) y usa **un solo material** para contenedores: `.glass` / `.industrial-card`.
- Radios coherentes por nivel: `1rem` control · `1.75rem` tarjeta · `2rem` panel de datos · `2.5rem` protagonista · `999px` píldora.
- Separa jerarquía con luminosidad y peso: `#f1f5f9` → `#94a3b8` → `#64748b`.
- Color solo para estados, siempre fondo translúcido al 10 % + borde al 25 %.
- Mono (`IBM Plex Mono`) para precios, SKUs y micro-etiquetas en mayúsculas con `tracking-wider` / `0.15em`.
- Botones y áreas táctiles de al menos 44 px. Para CTA principal usa la variante sólida (texto oscuro sobre `#f1f5f9`).
- Anillos de foco visibles: `focus-visible:outline outline-2 outline-white/50 outline-offset-2` además del anillo de 3px de los inputs.
- Respeta `prefers-reduced-motion` y `prefers-reduced-transparency`.
- Texto sobre vidrio: asegura contraste mínimo 4.5:1 (el vidrio depende del blob de atrás).

**No hagas**

- No introduzcas un color de marca cromático ni colores por defecto de Tailwind (`green-*`, `red-*`, `slate-*`) fuera de estados con los tokens.
- No mezcles el vidrio con superficies planas de borde grueso, `rounded-none` o sombras duras de desplazamiento (veta legada).
- No uses texto blanco sobre `bg-white/[0.12]` para acciones críticas (contraste ≈1.2:1).
- No uses `--gray-*` invertida del proyecto original ni tokens que no estén declarados en `:root`.
- No añadas `tailwind.config`: los tokens van en `:root` + `@theme inline`.
- No pongas imágenes a sangre en tarjetas; siempre sobre el plato oscuro.
- No uses `window.confirm()` para acciones destructivas; haz un modal de vidrio (`glass-strong`).
- No uses fuentes de peso sin cargar (cuida que cada `font-*` usado esté en `next/font`).

## 8. Checklist antes de entregar UI

- [ ] El fondo lleva blobs y grano; el contenido está en `z-10`.
- [ ] Todo contenedor usa `.glass*` / `.industrial-card` con los tokens, sin valores sueltos.
- [ ] Solo hay color en estados; el resto es la escala `#f1f5f9 / #94a3b8 / #64748b`.
- [ ] Hover con `-translate-y-1`, press con `.press`, easing `--ease-out-expo`.
- [ ] `aria-label` en botones de icono, `aria-invalid` en inputs con error, `role="alert"` en errores.
- [ ] Reduced motion y reduced transparency cubiertos.
