# TotalLINK Suite 培训中心

**TotalLINK Suite Academy**

[打开课程中心](index.html) · [七版式预览 V2.0](模板/六版式.html) · [逐课审片清单](模板/逐课审片清单.html)

课程中心按实际产品与功能组织。当前已完成客户支持门户 **全屏审看 R03 全套八课**（新增售前与入门「产品功能全景动画课」`CSP-OVW-001`＋七门原生 2× 1080p 重录实操课 `CSP-TKT-001` 至 `007`）。ERP 生产管理已收录业务流程课 [生产排程全景导览](index.html#ERP-SCH-001)，以 2026-12-31 的功能规划为教学依据。旧课号 P1-01 至 P1-07 仍可定位到同一课程；历史旧版 v1.1、R02 与过程样片均已按要求清理，仅保留 R03 定稿。

## 策划与制作

- [系列规划与统计口径](系列规划.md)
- [Q1–20 决策与落地文件](决策与落地.md)
- 课程目录与岗位学习路径以 [data/registry.js](data/registry.js) 与分产品清单（如 [data/csp.js](data/csp.js)、[data/erp.js](data/erp.js)）为单一数据源，支持多模块无冲突扩展及 `?embed=1#<课号>` 内嵌播放。
- 页面静态资产：`assets/fonts/` 为思源黑体 CN（SIL OFL 1.1）按页面用字裁剪的 500 / 700 两档 woff2 子集；`assets/thumbs/<课号>.jpg` 为 320×180 课程目录与岗位路径缩略图（由各课 `封面.jpg` 生成）。新增或改字、换封面后需重新生成这两类资产并核对无缺字。
- [统一模拟数据与案例](模拟数据.md)
- [视觉与声音规范 V2.0（全屏实操与动画导览版）](视觉规范.md)
- [课程制作模板 V2.0](模板/课程制作.md) · [逐课制作与审片清单](模板/逐课审片清单.html) · [系列制作与审片技能](../../.agents/skills/totallink-academy/SKILL.md)
- [上线与运维说明（prod-demo）](上线与运维说明.md)

## 本机播放

在本机桌面浏览器打开 `index.html`，无需服务器。视频、字幕、无字幕母版、音频分轨及封面存于 MediaStudio 私有库，课程目录和规范可单独离线查看。Orca 内置浏览器若限制从项目页访问私有媒体，请在 Orca 中直接打开私有库的「客户支持门户 P1（青透版）全屏审看 R03/index.html」。

私有媒体位置为 `~/Library/Application Support/MediaStudio/PrivateMedia/internal-selects/TotalLINK Suite 操作培训/`。目录中的成片、分轨和素材留在私有库。
