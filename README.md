# PetPet V1.0 — 桌面吃文件小狗

一只常驻电脑桌面的柴犬桌宠：把不要的文件拖给它，小狗会跑过去嗅一嗅确认，然后**一口一口把文件图标咬掉并飞出像素碎屑**，最后安全移入系统回收站 / 废纸篓。

## 核心特性（V1.0）

- **零外部素材依赖**：内置矢量柴犬绘制与 6 态动画（待机、巡逻、跑向文件、嗅探确认、张嘴啃咬、满足打嗝），拉下代码就能直接运行。
- **逐口啃咬视觉效果**：提取系统真实文件图标生成替身，每咬一口用锯齿遮罩裁切并采样图标主色生成重力碎屑粒子。
- **双保险安全删除**：
  - 默认吃前弹出确认气泡；也可右键切换“快捷开吃模式”。
  - 啃咬途中左键点小狗可以立刻**吐出来撤销**。
  - 全程强制使用 `send2trash` 移入系统回收站，绝不永久粉碎文件。
- **Windows 桌面图标坐标定位**：Windows 桌面文件优先尝试读取 `SysListView32` 真实图标坐标，普通文件夹与 macOS 自动降级到落点坐标。
- **文件“口味”彩蛋**：不同后缀与大小的文件会决定啃咬口数（3–5 口）并触发不同台词。

## 快速运行

需要 **Python 3.10+**（Windows 10/11 或 macOS）：

```bash
pip install -r requirements.txt
python main.py
```

### 使用方式
1. **拖拽投喂**：直接把文件拖到桌面上的小狗身上松手。
2. **菜单投喂**：右键小狗或系统托盘图标，点击「喂一个文件...」。
3. **撤销操作**：在确认气泡点「算了」，或在啃咬结束前直接左键点一下小狗让它吐出来。

## 打包成 Windows 可执行文件（.exe）

在 Windows PowerShell 中执行：

```powershell
.\build_windows.ps1
```

打包完成后直接双击 `dist\PetPet\PetPet.exe` 即可运行。

## 推送到 GitHub 仓库

```bash
git init
git add .
git commit -m "feat: PetPet V1.0 minimal runnable desktop file-eating dog"
git branch -M main
git remote add origin https://github.com/sunlull/petpet.git
git push -u origin main
```
