# Dental Appointment Scheduling System

> 基于 **Django (MVT)** 的牙科预约系统。目标：无冲突预约、清晰可用时段管理、患者与医生沟通。  
> 课程：ELEC3609/9609 — Assignment 2（Django 必选）  
> 截止：2025-10-22 11:59 PM（Week 11）

---

## 项目简介（MVP）
- 账户与角色：**Patient / Doctor**
- 医生搜索与详情、可预约时段（占位接口已就绪）
- 预约创建、防双订、改期/取消策略（≤2h 禁止）
- 预约历史、评分、消息（后续实现）
- 自定义**用户可见管理面板**（非 Django Admin）

---

## Yichen（A 负责人：Backend & MVT）已完成
**评分点对齐：MVT、模块化路由、异常处理、设置分离（dev/prod）、静/媒体配置**

- **MVT 骨架**：`accounts/ clinics/ appointments/ dashboard/ common/`
- **模块化路由**：根路由只 `include` 各 app 的 `urls.py`
- **统一返回与异常**：`common/responses.py (ok/err)`、`common/exceptions.py`、`common/middleware.py`
- **设置分离**：`config/settings/{base,dev,prod}.py`（`settings/__init__.py` 默认导入 `dev`）
- **静/媒体**：`STATIC_*`、`MEDIA_*` 已配置；`templates/` 目录就绪
- **服务入口**：`config/wsgi.py`、`config/asgi.py`
- **自定义用户**：`accounts.User(AbstractUser)` + `role` 字段（`PATIENT/DOCTOR`），迁移已通过
- **占位接口**（AJAX 可直接对接）  
  - `GET /api/ping`（健康）  
  - `GET /api/dentists`（空列表 + 分页结构）  
  - `GET /api/appointments/my`（空列表 + 分页结构）  
  - `POST /api/auth/login`、`POST /api/auth/register`（返回 501，占位）  
  - `GET /dashboard/`（自定义管理面板占位）
- **API 契约**：`docs/api.md`（v0.1 模板已提供，团队对齐）

> 建议项（可加分）：在 `config/settings/base.py` 末尾追加 **Password Validators** 与 **LOGGING** 
**注册接口（后端）最小实现的安全措施**
## 附录：认证（Auth）最小实现（后端）— 快速说明与测试

###  已实现内容（后端最小版）
- **会话型登录**（Django Session + CSRF），非 JWT。
- **密码复杂度**：启用 `AUTH_PASSWORD_VALIDATORS`（长度≥8、拒绝常见弱密码、拒绝纯数字、避免与用户属性相似）。
- **统一返回**：成功 `{ ok:true, data:{...} }`；失败 `{ ok:false, error:{ code, message } }`。
- **端点（Base URL: `/api`）**
  | 方法 | 路径              | 说明                  | 请求体（JSON）示例 |
  |------|-------------------|-----------------------|--------------------|
  | GET  | `/api/ping`       | 健康检查（下发 CSRF） | 无                 |
  | POST | `/api/auth/register` | 注册               | `{ "name":"Alice","email":"a@a.com","password":"Abcd1234!" }` |
  | POST | `/api/auth/login` | 登录（会话生效）      | `{ "email":"a@a.com","password":"Abcd1234!" }` |
  | POST | `/api/auth/logout`| 登出（清理会话）      | `{}`               |
  | GET  | `/api/auth/me`    | 获取当前登录用户      | 无                 |

> 成功返回示例：
```json
{ "ok": true, "data": { "id": 1, "username": "a@a.com", "email": "a@a.com", "role": "PATIENT" } }
```
### 后端认证与基础设施测试链路（已完成）

#### 本次完成内容

- **CSRF 流程修复**  
  - 修改 `base.py` → `CSRF_COOKIE_HTTPONLY = False`  
  - 确保前端 JS 能正确读取 `csrftoken`，解决了之前的 `403 CSRF verification failed` 问题。

- **注册接口验证**  
  - 用随机邮箱（`bob${Date.now()}@test.com`）成功注册新用户。  
  - 得到统一返回格式 `{ok: true, data: {...}}`，写入数据库无误。  
  - 遇到已存在邮箱时，返回 `{ok: false, error:{ code:'CONFLICT' }}`，验证了业务校验逻辑。

- **登录接口验证**  
  - 使用刚注册的邮箱+密码完成登录。  
  - 登录成功后，会话建立，`/api/auth/me` 返回当前用户信息：`id、username、email、role`。  
  - 符合 README 附录里定义的统一 JSON 格式。

- **登出接口验证**  
  - 成功调用 `/api/auth/logout` → 清理会话。  
  - 再访问 `/api/auth/me` → 返回未登录（401），验证了登出逻辑。

- **整体链路跑通**  
  - 注册 → 登录 → me → 登出 → 再 me，全流程成功。  
  - 说明 **后端会话机制、CSRF 校验、统一返回格式** 已经稳定可用。  
  - 这部分完全对齐 README 的“认证（Auth）最小实现”。

###  目录结构与职责（现有文件夹做什么）
```text
dental_app/
├─ manage.py
├─ docs/
│ └─ api.md # API 契约（v0.1），团队据此开发
├─ config/
│ ├─ urls.py # 根路由：只 include 各 app 的 urls（模块化）
│ ├─ wsgi.py / asgi.py # 服务入口
│ └─ settings/
│ ├─ base.py # 通用设置（apps/middleware/static/media/模板等）
│ ├─ dev.py # 开发（DEBUG=True、邮件到控制台）
│ ├─ prod.py # 生产占位（展示设置分离能力）
│ └─ init.py # 默认 from .dev import *
├─ common/ # 公共层（后端统一风格）
│ ├─ responses.py # ok()/err() 统一 JSON
│ ├─ exceptions.py # DomainError + 错误码
│ ├─ middleware.py # 异常转JSON、会话空闲超时
│ ├─ http.py # 分页与参数解析（所有列表接口统一体验）
│ ├─ policies.py # RESCHEDULE_WINDOW_HOURS = 2（全局单一来源）
│ └─auth.py #用法示例（B/C部分直接套）：@require_role("DOCTOR")、@require_role("PATIENT")、或 @require_auth
├─ accounts/ # 账户域
│ ├─ models.py # User(AbstractUser) + role
│ ├─ urls.py # /api/ping, /api/auth/
│ └─ views.py # ping + 登录/注册占位
├─ clinics/ # 医生/诊所/可用性（占位，后续填数据）
│ ├─ urls.py # /api/dentists, /{id}, /{id}/slots
│ └─ views.py
├─ appointments/ # 预约域（占位，后续填数据）
│ ├─ urls.py # /api/appointments, /api/appointments/my
│ └─ views.py
├─ dashboard/ # 自定义“用户可见”管理面板入口（非 Django Admin）
│ ├─ urls.py # /dashboard/
│ └─ views.py
├─ templates/ # 模板目录（前端用；含 base.html 等）
│ ├─ 404.html 用户友好错误页
│ ├─ 505.html 用户友好错误页
│ └─ base.html 接口供参考
│ ├─ urls.py # /dashboard/
└─ static/ # 自写 CSS/JS（前端维护）
```

### B. 数据库与安全（DB & Security）— *可以按照这个改*
- **模型**  
  - `accounts/`：如需 `Doctor` 扩展（`OneToOne → User`）  
  - `clinics/`：新增 `models.py`（`Clinic / Specialty / Dentist(OneToOne→Doctor, FK Clinic, M2M Specialty) / Availability / ExceptionDay`）  
  - `appointments/`：`Appointment(UNIQUE(dentist,start_at)) / Message / Rating / AuditLog`
- **接口**  
  - 在 `accounts/views.py` 实现注册/登录/登出/激活/MFA（按 `docs/api.md`）  
  - 在 `clinics/views.py`、`appointments/views.py` 填充真实数据流
- **指令**  
  ```bash
  python manage.py makemigrations clinics appointments
  python manage.py migrate

### C. 前端与 AJAX/现代网页（Frontend & Modern Web）— *可以按照这个改*

- **模板 (templates/)**  
  例如：`templates/dentists_list.html`

- **静态资源 (static/)**  
  - `static/css/app.css`  
  - `static/js/app.js`

- **AJAX**  
  使用 `fetch('/api/...')` 按照 `docs/api.md` 渲染列表/表单反馈。

- **现代前端（可选其一）**  
  - 组件化（Vite / Webpack）  
  - 或 WebSocket 实时（全局通知 / 预约状态）


### D. 测试、文档与项目管理（QA, Docs & PM）— *可以按照这个改*

- **测试**  
  - 路径：`accounts/tests/`, `clinics/tests/`, `appointments/tests/`  
  - 覆盖：views / models / 核心逻辑  
  - 运行：  
    ```bash
    python manage.py test -v 2
    ```

- **文档**  
  - 维护 `docs/api.md`  
  - 新增/调整端点时随进度更新  

- **仓库管理**  
  - 分支 / PR / 评审  
  - `.gitignore` 保持清洁  
  - `README` 保持最新


### 本地运行（Windows + VSCode）注意
已在 config/settings/__init__.py 默认导入 dev，无需环境变量。

# 安装（最小依赖）
pip install django
# 首次或更新模型后迁移
python manage.py makemigrations accounts
python manage.py migrate
# 启动
python manage.py runserver


# 已完成自测：
http://127.0.0.1:8000/api/ping
http://127.0.0.1:8000/api/dentists