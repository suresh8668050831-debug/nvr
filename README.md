# VisionGuard / Frigate hands-on lab

This repository holds the result of a hands-on check of the VisionGuard engineering
handbook against Frigate **0.19.0 (commit `5cbfe3be`)**.

- 25 of 26 modules were executed on a real Docker stack, and their output was saved.
- Module 26 (team role-play) was not run.
- All runs were made on 2026-12-12 and 2026-12-14.
- The Docker image `frigate:latest` was already built and was not rebuilt.

## Folder structure

| Folder | What it holds |
|---|---|
| `01-engineering-handbook/` | The original engineering handbook, `Engineering-Handbook-VISIONGUARD.pdf` (93 pages, 26 modules). |
| `02-modules-guide/` | `VisionGuard_Modules_1-26_Beginners_Guide.pdf`: a 12-page guide for beginners, with one explained section per module. |
| `03-report/` | `REPORT.md` (all measured numbers, module by module), `SETUP.md` (how to start and stop the system), and the source and prototype check scripts. |
| `04-evidence/` | Saved output of every lab, plus `INDEX.md`. `labs_docker/` holds the Docker labs (06 to 25). |
| `05-scripts/` | One script per lab: `lab07` to `lab25`, the go2rtc and dashboard services, and `make_handbook_pdf.py`. |
| `06-config/` | The running `config.yml`, `docker-compose.yml` and `labelmap.txt`. |
| `07-media/` | The test clips used by the labs: 720p, 360p, HEVC, a corrupt file, a person clip and two dog clips. |
| `08-database-backup/` | The database backup taken in module 13 (3.4 MB). |
| `09-frigate-source/` | The Frigate source code at the exact commit that was tested (`5cbfe3be`, version 0.19.0). |
| `10-casts/` | 29 asciinema `.cast` recordings. Each one prints saved evidence, `REPORT.md`, `SETUP.md` or `docker ps`. They do not run the labs again. Play one with `asciinema play 10-casts/m09_detector_truth.cast`. |

## Results at a glance

| | |
|---|---|
| Modules executed with saved evidence | 25 |
| Modules left partly done | 0 |
| Modules not run | 1 (26, team role-play) |
| Source checks | 46 of 50 pass; 4 failures are real handbook drift |
| API cases | 79 of 79 |
| Security controls held | 28 held, 10 findings |

Read `03-report/REPORT.md` for the full numbers, and `04-evidence/INDEX.md` for the
file that proves each module.

## Main limits of this run

- No browser was installed. The web UI was checked by HTTP and login only.
- No hardware acceleration (no `/dev/dri`). The detector ran on the CPU.
- The cameras were looping video clips, not real cameras.
- The load curve covers 1 to 3 cameras. The 8-camera figure is a model, not a measurement.

## How to repeat a lab

```bash
./05-scripts/start_docker_lab.sh          # fake cameras + docker compose up
python3 05-scripts/lab14_api_suite.py     # one example
./05-scripts/stop_docker_lab.sh
```

The scripts expect the layout of the original working folder
(`evidence/`, `media/`, `docker-config/`). Change the paths inside a script if you
run it from this repository.

## Note

`08-database-backup/` holds a backup of a lab database. It may contain the lab user
name and password hash. Do not use this database outside the lab. The password file
itself is not published here.

## Source code

`09-frigate-source/` is a copy of the Frigate source at commit `5cbfe3be`
(version 0.19.0), which is the version used in all the labs. It comes from
https://github.com/blakeblackshear/frigate and is MIT licensed (see
`09-frigate-source/LICENSE`). The `.git` history of Frigate is not copied, so
this folder holds the files only.

The `venv/`, `docker-media/` and `logs/` folders of the original working folder
are not published, because they are large machine-made data and not source code.
