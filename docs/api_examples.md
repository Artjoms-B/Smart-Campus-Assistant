# API examples

## Health

```bash
curl -s http://localhost:8000/health
```

## Chat

```bash
curl -s -X POST http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"user":"alice","message":"How do I request IT support?"}'
```

## Admin: list FAQs

```bash
curl -s http://localhost:8000/admin/faqs \
  -H 'X-Admin-Password: change-me'
```

## Admin: create FAQ

```bash
curl -s -X POST http://localhost:8000/admin/faqs \
  -H 'Content-Type: application/json' \
  -H 'X-Admin-Password: change-me' \
  -d '{"question":"Where is the library?","answer":"Main library is Building A, 2nd floor.","tags":"directions"}'
```
