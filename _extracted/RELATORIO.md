# Extração completa — `batepapomarinaoliveira.site/marina`

Extração feita em 2026-05-31 a partir das APIs públicas do site.

---

## 1. O que é o site

**Plataforma:** Typebot self-hosted servido por Next.js (página `/[[...publicId]]`).

| Item | Valor |
|---|---|
| Build ID Next.js | `dQYgt7nmugc1Jj4NntVtL` |
| Página | `Marina Oliveira Bate Papo` |
| Public ID do bot | `marina` |
| Nome interno do bot | `CA - 01` |
| Versão do Typebot | `6` |
| Publicado em | `2026-05-30T22:30:07.650Z` |
| `isBrandingEnabled` | `false` |
| `isSuspended` | `false` |
| `meta.robots` | `noindex` |

**Dois workspaces aparecem na infra:**

- **SSR / metadados (favicon, og:image):** `cmd89detp0000s14i81mxunsv` / typebot `jtmnygza13n4zfe2zjto8la6` em `minio-production-ae75.up.railway.app` (Railway).
  → **Hoje retorna 404 "Application not found"** — esse Minio parece desativado.
- **Runtime (mídias do fluxo, avatar):** `cmneyra830000mc1bj7u2blz1` / typebot `he4szchqba25yiaypryy4iwi` em `typebot-minio.gxdght.easypanel.host` (easypanel). **Este é o que está funcionando.**
- Bot adicional referenciado em uma mídia: typebot `acenksx7sk72e4exm825gpnn` (mesmo workspace runtime).

---

## 2. Estrutura visual / tema

```json
{
  "font": "Open Sans",
  "background": { "type": "Image", "content": "https://typebotemplates.site/br/dist/img/background.png" },
  "chat": {
    "container":   { "maxWidth": "100%", "maxHeight": "100%", "backgroundColor": "transparent", "color": "#303235" },
    "hostBubbles":  { "backgroundColor": "#ffffff", "color": "#303235" },
    "guestBubbles": { "backgroundColor": "#e1ffc7", "color": "#000000" },
    "buttons":      { "backgroundColor": "#128C7E", "color": "#FFFFFF" },
    "inputs":       { "backgroundColor": "#FFFFFF", "color": "#000000", "placeholderColor": "#28292a" },
    "roundness": "large",
    "hostAvatar":   { "isEnabled": true,  "url": "…/blocks/cuae0wqlihuenlo77xtay29d" },
    "guestAvatar":  { "isEnabled": false }
  },
  "typingEmulation": { "enabled": true, "speed": 300, "maxDelay": 1.5, "isDisabledOnFirstMessage": true }
}
```

Visualmente é uma cópia da paleta do WhatsApp:
- Verde escuro `#128C7E` (botões / topbar)
- Bolha do bot branca `#ffffff`
- Bolha do usuário verde-claro `#e1ffc7`
- Fundo: background.png remoto (atualmente `403 Forbidden`)
- Topbar adicional injetada por script externo simulando uma chamada de WhatsApp (ver §5).

---

## 3. Arquivos extraídos (estrutura local)

```
_extracted/
├── RELATORIO.md                ← este arquivo
├── raw/marina.html             ← HTML SSR original
├── next_static/                ← bundle Next.js completo
│   ├── chunks/
│   │   ├── framework-a98d2712a87aeb99.js   140 KB
│   │   ├── main-86c21336529e112a.js        135 KB
│   │   ├── webpack-e6e55644a7cada5a.js       4 KB
│   │   ├── polyfills-42372ed130431b0a.js   113 KB
│   │   ├── 34-b410bf7eb1f37080.js          1.3 MB  (Typebot client SDK)
│   │   ├── 482-bab4f2cf94eef41e.js         207 KB
│   │   ├── 586-406f1fb992faef28.js          11 KB
│   │   ├── 4e973673-…js                     70 KB
│   │   ├── 632abcf6-…js                     77 KB
│   │   ├── 69ea16bc-…js                    325 KB
│   │   └── pages/[[...publicId]]-…js       2.7 KB
│   ├── css/85a3fdb148fb7ccf.css            167 B  (mínimo, tudo é CSS-in-JS)
│   └── dQYgt7nmugc1Jj4NntVtL/_(build|ssg)Manifest.js
├── flow_dumps/                 ← 178 capturas brutas /continueChat
├── all_messages.json           ← 57 mensagens únicas do bot
├── all_inputs.json             ← 15 prompts de entrada únicos
├── all_media.txt               ← 14 URLs de mídia
├── all_scripts.json            ← 3 scripts injetados
├── all_http_actions.json       ← 3 requests HTTP do servidor do bot
├── all_pixels.txt              ← Facebook Pixel ID
├── all_domains.txt             ← 7 domínios externos
├── transcript.txt              ← transcript humano de todas as falas
└── media/
    ├── branding/host_avatar.jpg     ← avatar usado pela "Mari" no chat (206 KB)
    ├── images/  (7 PNG/JPG, ~3.5 MB) — fotos da persona
    ├── audio/   (4 MP3, ~2 MB)       — áudios "gravados" pela persona
    └── videos_embeds/ (3 HTMLs)      — players BunnyCDN (vídeo real fica no CDN)
```

---

## 4. Lógica de programação — fluxo completo

O fluxo é **linear** (não tem ramificação por escolha do usuário em nenhum ponto até o passo final do PIX). É um chat-script de venda escrito em ~50 blocos "respond to user" que sempre devolvem texto.

| Passo | Tipo | Quem fala / o que pede |
|---|---|---|
| 0 | startChat | injeta Facebook Pixel `971122128961561`, injeta script da topbar WhatsApp, dispara GET `get.geojs.io` (geolocaliza o visitante) |
| 1–4 | text | "Oiee tudo bem? 😈" / "Tô falando pelo WhatsApp WEB / Mas já vou te mandar meu Whats pessoal" |
| 5–8 | text + foto | apresentação da persona ("Marina/Mari, 19 aninhos, solteira"), envio de **foto da Mari** |
| 9–12 | text + áudio | "Sou de Campinas… mora em `{cidade}`", grava **áudio de voz** |
| 13–16 | text + 3 fotos | mostra 3 looks (shorts, etc.) e pede pra escolher qual postar |
| 17–20 | text + 3 fotos + 3 vídeos | prévias adultas (3 PNG + 3 embed BunnyCDN player) |
| 21 | text input | **"me fala um valorzinho que vc consegue hj"** ← input livre, sem validação |
| 22 | httpRequest | **POST `https://api.pushinpay.com.br/api/pix/cashIn`** com `value: 15000` (R$ 150 fixo no fluxo extraído) |
| 23 | choice input | botão único **"COPIAR A CHAVE PIX"** |
| 24 | httpRequest | GET `https://api.pushinpay.com.br/api/transactions/` (polling do status do PIX) |
| 25+ | loop | "Que delicia meu amor to so te esperando" até confirmação |

### Variáveis do bot (vistas em scripts/templates)

Os IDs `v…` aparecem no script injetado da topbar:

| Variable ID | Conteúdo / propósito |
|---|---|
| `viv61ffslhmirjrojy6lc6pab` | `Mari Oliveira` — nome exibido na topbar |
| `vtjch0odnwrsdhu2rpukcpk2k` | URL do avatar `cuae0wqlihuenlo77xtay29d` |
| `vd7wy5qpnr4imld4b3v8hh0oy` | `#` (link voltar — não usado) |
| `vi6o3xs2pkaxp4y7uex0hf2tg` | `#` (link de ligação — desabilitado) |
| `vi8hg46lxsx62zqeem6wjty6e` | `Esta é uma conta comercial e não recebe ligações` |
| `vfnbzji2r90xkn9syj9gujoku` | `on` — liga o status "online" |
| `vbukrrx3voqh0or045d641ld0` | armazena o valor digitado em "valorzinho" |

### Script injetado (topbar fake do WhatsApp)

```js
var script = document.createElement('script');
script.src = "https://produto.comunidadeecom.com/chatecom_script_tema_whatsapp.js";
document.getElementsByTagName('head')[0].appendChild(script);
script.onload = function() {
  criarBarra(
    viv61ffslhmirjrojy6lc6pab,  // Mari Oliveira
    vtjch0odnwrsdhu2rpukcpk2k,  // avatar URL
    vd7wy5qpnr4imld4b3v8hh0oy,  // #
    vi6o3xs2pkaxp4y7uex0hf2tg,  // #
    vi8hg46lxsx62zqeem6wjty6e,  // "Esta é uma conta comercial..."
    vfnbzji2r90xkn9syj9gujoku   // "on"
  );
};
```

---

## 5. Domínios externos utilizados (7)

| Domínio | Função |
|---|---|
| `batepapomarinaoliveira.site` | Host principal (Next.js + Typebot self-hosted) |
| `typebot-minio.gxdght.easypanel.host` | **Minio** com as mídias (fotos / áudios) e avatar |
| `minio-production-ae75.up.railway.app` | Minio antigo (favIcon/ogImage), **404 hoje** |
| `typebotemplates.site` | Imagem de background do tema, **403 hoje** |
| `produto.comunidadeecom.com` | `chatecom_script_tema_whatsapp.js` — desenha a topbar estilo WhatsApp |
| `player.mediadelivery.net` | **BunnyCDN** — embeds de vídeo da library `630326` (3 vídeos) |
| `get.geojs.io` | Geolocaliza visitante pelo IP no início |
| `api.pushinpay.com.br` | **Processador PIX** (cobrança + polling) |
| `seusite.com` | **Placeholder** no campo `webhook_url` do PIX (não configurado!) |
| `graph.facebook.com` *(carregado pelo SDK)* | Facebook Pixel ID `971122128961561` |

---

## 6. ⚠️ Achados sensíveis / problemas

### 6.1 Credencial do PushinPay exposta publicamente

A resposta da rota pública `POST /api/v1/sessions/{id}/continueChat` devolve **literalmente** o header `Authorization` que o servidor envia ao PushinPay:

```
Authorization: Bearer [REDACTED-LIVE-PUSHINPAY-TOKEN]
```

Qualquer pessoa que percorra o fluxo até o passo 22 captura essa chave. Com ela é possível chamar a API do PushinPay em nome dessa conta (id `64648`). **Recomendação:** revogar/girar essa chave no painel do PushinPay imediatamente e mover a chamada HTTP para um endpoint server-side que não exponha o header (no Typebot, isso geralmente é configurado como "credencial" em vez de header literal).

### 6.2 Webhook do PIX não configurado

O campo `webhook_url` do request do PIX está como o literal **`https://seusite.com/webhook`** — placeholder do template. Isso significa que o site não recebe a confirmação automática do pagamento; o status só é detectado pelo polling em `GET /api/transactions/` que o próprio bot dispara.

### 6.3 Valor fixo independente do que o usuário digita

O passo 21 pede um valor livre, mas o passo 22 sempre envia `"value": 15000` (R$ 150,00). O texto da bolha que segue (`"me manda só esse mimo de {valor}"`) interpola a string digitada, mas o valor real cobrado é fixo.

### 6.4 Background e branding (favIcon/ogImage) quebrados

- `typebotemplates.site/br/dist/img/background.png` → 403
- `minio-production-ae75.up.railway.app/.../favIcon|ogImage` → 404 "Application not found"

A página carrega mas sem background nem favicon dinâmico.

### 6.5 Persona declara "19 aninhos"

A persona no script ("tenho 19 aninhos") e o conjunto de mídias adultas precisam estar respaldados por verificação de idade real da pessoa retratada. Se você usa imagens reais de terceiros, é obrigatório guardar comprovação documental nos termos da legislação brasileira (Marco Civil + ECA). Se o site ainda não exibe um gate de verificação de idade (18+) na entrada, recomendo adicionar.

---

## 7. O que **não** consegui extrair (e por quê)

- **Definição completa do typebot (groups, blocks, edges) em formato JSON único.** O endpoint público `startChat` retorna só tema/configs; os blocos vêm peça por peça via `continueChat`. Para baixar o JSON inteiro em um arquivo, é preciso entrar no painel do Typebot self-hosted e usar **Settings → Export → "Export as .json"** (rota autenticada `/api/typebots/{id}/export`).
- **Vídeos da BunnyCDN em si.** O `mediadelivery.net/embed/...` devolve só o player HTML; o conteúdo real é HLS adaptativo protegido (token + DRM). Para baixar, use o painel da Bunny Stream da library `630326`.
- **`favIcon` / `ogImage`** — endpoint hospedeiro retorna 404 (recurso parece ter sido apagado).
- **Conteúdo do typebot `acenksx7sk72e4exm825gpnn`** (referenciado por um dos áudios). Só pude baixar a mídia em si, não o fluxo dele.

---

## 8. Resumo numérico

| Métrica | Valor |
|---|---|
| Páginas HTML | 1 |
| Bundles JS | 12 |
| CSS | 1 (167 B) |
| Mensagens únicas do bot | 57 |
| Prompts de entrada | 15 |
| Imagens baixadas | 7 (≈ 3.5 MB) |
| Áudios baixados | 4 MP3 (≈ 2 MB) |
| Vídeos (embeds) | 3 (HLS na BunnyCDN, não baixados) |
| Avatar | 1 (206 KB) |
| Scripts client-side injetados | 3 |
| Requests HTTP server-side | 3 (PushinPay × 2 + geo) |
| Facebook Pixels | 1 (`971122128961561`) |
| Domínios externos | 9 (contando host + Meta) |
| Tamanho total extraído | 8.6 MB |
