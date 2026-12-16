# Local Deployment

## Steps

```powershell
.\scripts\build.ps1     # artefact: todo-app\target\todo-app-0.0.1-SNAPSHOT.jar
.\scripts\run.ps1       # serves http://localhost:8080
```

## Smoke check

| Check | Command | Expected |
|-------|---------|----------|
| Health | `Invoke-RestMethod http://localhost:8080/actuator/health` | `status = UP` |
| UI | open http://localhost:8080 | Todo Manager page |
| API | `Invoke-RestMethod http://localhost:8080/api/tasks/stats` | JSON with `total` |

## Rollback

Stop the process and start the previous jar. Data lives in `todo-app/data/` and is kept across restarts. Delete the folder to reset.
