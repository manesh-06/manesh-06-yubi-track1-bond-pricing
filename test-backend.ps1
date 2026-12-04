$ErrorActionPreference = "Stop"
if (Test-Path ".\.venv\Scripts\python.exe") {
  .\.venv\Scripts\python.exe -m unittest discover -s tests -v
} else {
  py -m unittest discover -s tests -v
}
exit $LASTEXITCODE
