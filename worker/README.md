# GymCatch Worker Proxy

Cloudflare Worker sebagai proxy ke Hugging Face Space privat. Worker menyuntikkan
`HF_TOKEN` di sisi server, sementara frontend hanya mengirim JWT user lewat
`X-App-Token`.

## Prasyarat

- Node.js
- Wrangler v3 atau lebih baru

## Install Wrangler

```powershell
npm install -g wrangler
```

## Login

```powershell
wrangler login
```

## Set Secret

Jalankan dari folder `worker/`:

```powershell
wrangler secret put HF_TOKEN
```

Saat diminta, paste token Hugging Face yang diawali `hf_`.

## Konfigurasi

Edit `wrangler.toml` bila perlu:

- `HF_BASE_URL`: URL Space Hugging Face
- `ALLOWED_ORIGIN`: origin frontend Cloudflare Pages

`HF_TOKEN` tidak ditulis di `wrangler.toml`; nilainya disimpan sebagai secret.

## Deploy

```powershell
wrangler deploy
```

Setelah deploy, catat URL Worker yang muncul, misalnya:

```text
https://gymcatch-proxy.koribantes.workers.dev
```

Frontend Cloudflare Pages untuk proyek ini: `https://koribantes.pages.dev`.

## Pemakaian dari Frontend

Untuk endpoint yang butuh login, frontend mengirim:

```http
X-App-Token: <JWT dari /api/login>
```

Worker akan:

- menyuntikkan `Authorization: Bearer <HF_TOKEN>` untuk akses Space privat
- meneruskan `X-App-Token` ke backend
- menangani CORS dan preflight `OPTIONS`
- mengekspos header `Content-Disposition` dan `Content-Length` untuk unduhan
- memakai timeout 180 detik untuk `/api/analyze`
- memakai timeout 30 detik untuk endpoint lain

Jangan menaruh `HF_TOKEN` di frontend atau repository.
