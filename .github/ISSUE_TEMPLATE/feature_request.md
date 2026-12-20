---
name: Feature request
description: Propose a change to Folio FM
labels: enhancement
title: "[feature]: "
---

## Problem

What is hard or impossible today, and who it affects.

## Proposal

What you want to change. Name the file or route involved.

## Pinned-stack impact

The clean pass is locked to `qwen3:8b` with `think: false` and `keep_alive: 0`, and `torch==2.8.0`, `kokoro==0.7.8`, and `fonttools` are pinned in `requirements.txt`. Say explicitly if your proposal touches any of these, and why the change is needed.

## Verification plan

How you would prove the change works, for example a `drive.sh` run or a specific HTTP route to exercise.
