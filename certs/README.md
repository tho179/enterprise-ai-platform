# Extra root certificates for the containers

Some antivirus products (here: Norton Web/Mail Shield) inspect HTTPS by
re-signing every certificate with their own root. Windows trusts that root;
the containers do not, so `npm ci`, `mvn`, Hugging Face downloads and LLM calls
fail with "unable to verify the first certificate".

Fix on such a machine:

```powershell
powershell -ExecutionPolicy Bypass -File certs/export_windows_ca.ps1        # writes certs/extra-ca.pem
```

then add `EXTRA_CA_FILE=./certs/extra-ca.pem` to `.env` and rebuild / restart:

```bash
docker compose build frontend backend
docker compose up -d
```

- Build time: frontend (npm) and backend (maven) read the file as a Docker
  build secret; it never ends up in the final images.
- Run time: ai-service mounts `./certs` read-only and adds `extra-ca.pem` to
  the CA bundle used by requests, httpx and Hugging Face (`app/_extra_ca.py`).

`*.pem` files here are git-ignored except the empty `none.pem`, the default
when no extra certificate is configured. Only a public root certificate is
exported, never a private key. Machines without TLS inspection need nothing.
