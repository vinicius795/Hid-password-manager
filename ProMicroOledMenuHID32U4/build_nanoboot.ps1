$ErrorActionPreference = 'Stop'

$SketchPath = Split-Path -Parent $MyInvocation.MyCommand.Path

& arduino-cli compile `
  --fqbn arduino:avr:leonardo `
  --build-property upload.maximum_size=32256 `
  $SketchPath
