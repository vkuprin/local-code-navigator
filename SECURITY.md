# Security

## Supported version

Only the latest plugin version is supported. Which clients, servers, systems and runtimes
are tested is in [COMPATIBILITY.md](COMPATIBILITY.md).

## Reporting a problem

Use GitHub's private vulnerability reporting for this repo. Please do not open a public
issue for a security problem.

Include the plugin version, the coding agent and its version, your OS, the steps to
reproduce it, and any logs, with secrets removed.

## What runs on your machine

This repo has configuration, a small Python launcher and guidance text. When the plugin
starts, `uv` downloads and runs the pinned `serena-agent`, `semble` and `filelock`
packages, and Semble downloads an embedding model. Check those projects before you install
it somewhere sensitive. The plugin contains no credentials.
