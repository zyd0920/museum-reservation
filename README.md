# 博物馆讲解预约管理系统（Streamlit 公网版）

基于 **Streamlit + SQLite** 的演示版，可以部署到 Streamlit Community Cloud，得到一个公网可访问的网址。

## 功能

- 开场问候：「您好，欢迎使用博物馆预约管理系统」
- 身份选择：
  - **游客**：查询讲解员、查询展览、查看个人信息（按编号或手机号）
  - **管理员**：5 张表的查看 / 新增 / 修改 / 删除，以及自定义 SELECT 查询
- 内置视图：`v_slot_detail`、`v_reservation_detail`、`v_guide_slot_count`
- 演示数据：讲解员 7、展览 6、游客 7、场次 7、预约 8 条（来自本地 MySQL 导出）

## 本地运行

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

浏览器会自动打开 http://localhost:8501。

## 部署到 Streamlit Community Cloud

1. 把本项目推送到 GitHub 仓库
2. 打开 https://share.streamlit.io ，用 GitHub 账号登录
3. 点 **Create app** → 选择仓库和分支 → Main file path 填 `streamlit_app.py`
4. 点 **Deploy**，等待构建完成
5. 会得到一个 `https://xxxx.streamlit.app` 的公网地址

## 说明

- 公网版使用 SQLite（`museum.db`），数据是演示快照；Streamlit Cloud 的文件系统不持久，重启后会恢复初始数据。
- 线上不连接本地 MySQL，也不包含任何数据库密码或 API Key。
