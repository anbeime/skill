---
name: diypets-creator
description: Create, rig and animate SVG desktop mascots through the DIYPets MCP server; requires the native diypets binary.
version: 1.0.0
author: smresponsibilities
tags:
  - desktop-pet
  - svg
  - mcp
license: MIT
---

# DIYPets Creator

Create, rig and animate SVG desktop mascots through the DIYPets MCP server.

## 任务目标
Create a custom desktop pet from SVG artwork, auto-rig its named parts, spawn it on the desktop, and control reactions through the DIYPets MCP server.

## 使用方式
Install the native binary first: `winget install --id smresponsibilities.diypets --exact --source winget`, `scoop install diypets`, `brew install smresponsibilities/diypets/diypets`, or `cargo install diypets --locked`.
Configure MCP locally over stdio: command `diypets`, args `["mcp"]`. No account or API key.
Call `list_herd` first, then `create_pet_from_svg` with named SVG groups (body, legs, face, tail), then `spawn_pet`.

## 核心逻辑
The MCP server exposes seven tools: `create_pet_from_svg`, `react_pet`, `say`, `drop_ball`, `spawn_pet`, `set_follow_cursor`, `list_herd`.
Visible pets and reactions require the DIYPets desktop app running on Windows, macOS or Linux; the headless stdio bridge can initialise and list tools without a display.

## 注意事项
Creating and spawning pets changes local desktop state. Ask before installing software. Do not claim a pet is visible from a successful MCP response alone.

## 示例
User: "Make me a small orange cat desktop pet." Draw named-group SVG, call `create_pet_from_svg`, then `spawn_pet`, then confirm with `list_herd`. Illustrative example, not a measured test.

Upstream: https://github.com/smresponsibilities/diypets/tree/main/skills/diypets-creator (MIT)
