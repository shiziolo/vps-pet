# 🐱 vps-pet · 终端赛博电子宠物

![Python](https://img.shields.io/badge/Python-3.6+-blue?style=flat-square&logo=python)
![Platform](https://img.shields.io/badge/Platform-Linux-green?style=flat-square&logo=linux)
![Dependencies](https://img.shields.io/badge/Dependencies-Zero-orange?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-purple?style=flat-square)

**养在 Linux 终端里的赛博电子宠物！** 实时感知你的 VPS 算力、内存与网络呼吸，用动态表情和中文语录汇报服务器健康状态。

## ✨ 核心特性
<img width="669" height="278" alt="vps-pet" src="https://github.com/user-attachments/assets/9983cd00-a928-45dc-bd00-008197ee105e" />


- **零依赖单文件**：仅使用 Python 3 原生标准库，不污染系统环境，1 秒启动。
- **状态驱动情绪**：
  - 😴 **摸鱼打盹**（CPU < 15%）：服务器岁月静好，小猫安心睡觉。
  - 😺 **活力巡逻**（CPU 15% ~ 60%）：业务平稳运行，愉快摇尾巴。
  - 🥵 **满头大汗**（CPU > 60% 或内存 > 80%）：高负载预警，提醒排查进程。
  - 🎉 **长寿勋章**（连续运行 > 30 天）：解锁稳定运行专属成就。
- **双模式支持**：支持**实时动态看板模式**与**单次快照模式（`--once`）**，可轻松接入 SSH 登录欢迎画面（MOTD）。

## 🚀 快速开始

### 1. 直接运行（实时动态模式）

```bash
curl -fsSL "https://raw.githubusercontent.com/shiziolo/vps-pet/main/vps_pet.py" -o vps_pet.py && python3 vps_pet.py
