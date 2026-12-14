# Avestra AI website

React + TypeScript + Tailwind CSS frontend for Avestra AI. The main feature is
the drag-and-drop flow: **drop a photo → preview → Identify bird → result →
full bird profile.**

## Run it

Requires Node.js 20 or newer (LTS recommended).

```powershell
cd web
npm install
copy .env.example .env.local   # then edit if you have a backend
npm run dev                    # http://localhost:5173
```

Other scripts: `npm run build` (type-check and production build),
`npm run typecheck`, `npm run preview`.

## Demo mode vs real backend

| `VITE_API_URL` in `.env.local` | What happens |
|---|---|
| empty (default) | **Demo mode.** A banner says so. The photo is *not* analysed; results show six sample species, each labelled as demo data. |
| `http://localhost:8000` | Real mode. The photo goes to `POST /predict` on the FastAPI backend. |

Demo data lives in `src/data/demoBirds.ts` and `src/api/demo.ts` only, and is
never used when a backend is configured.

## Folder structure

```
src/
  config.ts              all settings, read from .env.local
  types/bird.ts          data shapes shared with the backend (see API_CONTRACT.md)
  api/
    client.ts            fetch helper + ApiError
    predict.ts           POST /predict (XMLHttpRequest, for upload progress)
    birds.ts             GET /birds, /birds/search, /birds/{id}
    demo.ts              demo-mode stand-ins (clearly marked)
  hooks/
    useImageUpload.ts    drag-and-drop, file picker, paste, validation, preview
    useIdentify.ts       request state: idle → uploading → processing → done/error
    useLocalStore.ts     favourites + history in localStorage
    useAsync.ts          loading/error/data for page requests
  lib/
    validateImage.ts     type, extension, size, decodable, minimum pixel size
    thumbnail.ts         small history thumbnails
    sessionPhoto.ts      keeps your photo for the profile page
  components/
    upload/              Dropzone, ImagePreview, ProgressOverlay, ViewfinderCorners
    identify/            IdentifyExperience (wires upload + identify), ResultPanel
    bird/                BirdCard, BirdImage, ConservationBadge, FavouriteButton
    layout/              Header, Footer, Layout, Logo
  pages/                 Home, Bird, Explore, History, Favourites, About
```

Upload logic (`useImageUpload`) and prediction logic (`useIdentify` /
`api/predict.ts`) are deliberately separate: either can change without
touching the other.

## Connecting the backend later

1. Implement the endpoints in `API_CONTRACT.md` in FastAPI.
2. Enable CORS for `http://localhost:5173`.
3. Set `VITE_API_URL=http://localhost:8000` in `.env.local` and restart `npm run dev`.

## Not done yet

- Range map: the profile page shows a map only when the backend sends verified
  `range_geojson`; no map library is installed until that data exists.
- Bird photos: none are bundled. Add licensed images (with credit) through the database.
- Camera capture, accounts, server-side history: later milestones.
