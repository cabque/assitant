# 保研加分小助手

一个基于 Django + Django REST Framework 的保研加分材料提交与教师审核管理系统：学生上传加分证明材料，教师/管理员审核，审核通过后自动汇总学生总加分。

> 当前仓库是课程/团队项目原型，不是学院官方系统。请不要录入真实学生的敏感材料。
>
> 历史说明：仓库历史中曾合并过另一套独立实现（`GradeTeachProject/` + `score_helper/`，有自己的账号体系和推免计分原型），已从当前主线移除，可在 git 历史中查看。

## 功能

- 学生端：注册、登录、密码重置、个人档案维护、证明材料上传、提交记录与状态查看、撤回待审核申请。
- 教师/管理员端：教师仪表盘、待审核列表、审核通过/驳回、审核人记录、Django Admin。
- 自动汇总：审核通过后根据已通过项目重算学生总加分；分值项修改、提交记录删除时同步重算。
- 权限与文件：提交详情只对本人和 staff 可见；证明材料通过受保护的视图返回，不再直接暴露 `/media/`。
- 上传校验：支持 PDF、Word、JPG、PNG，单个文件不超过 10MB。

## 技术栈

- Python 3.13 / Django 5.2 / Django REST Framework
- SQLite（开发默认；部署时建议切换 PostgreSQL）
- Bootstrap 页面模板；Django Admin

## 本地启动

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

打开 <http://127.0.0.1:8000/>。

### 演示流程

1. 使用 `createsuperuser` 创建的账号登录 Django Admin（/admin/）。
2. 在“加分项目”中新增若干项目（名称、类别、级别、分值）。
3. 教师账号：在 Admin 中新建用户，再创建对应的“教师档案”；保存档案后会自动加入 teachers 组并设为 staff。也可以直接用超级管理员审核。
4. 学生注册入口：<http://127.0.0.1:8000/api/register/>；注册后上传证明材料。
5. 教师访问 <http://127.0.0.1:8000/teachers/dashboard/> 或主站的“提交记录管理”审核；审核通过后学生总分会自动更新。

## 配置

配置通过环境变量读取，均有开发默认值：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | 开发用占位值 | 部署时必须替换 |
| `DJANGO_DEBUG` | `1` | 部署时设为 `0` |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost,testserver` | 逗号分隔 |

## 测试

```bash
python manage.py test students teachers
```

测试覆盖审核后总分重算、权限校验、证明文件访问控制、上传文件校验、教师档案权限同步等核心行为。

## 当前限制

- 计分规则目前是“已通过的项目分值直接相加”，还没有实现学业成绩加权、封顶、团体分摊、去重等推免细则。
- 同一学生重复通过同一加分项目可能会重复计分，尚未做业务层面的去重。
- 审核意见字段已存在并可在 Django Admin 维护，但前端审核按钮暂未采集审核意见。
- 未提供排名公示、申诉、通知、Excel 导入导出。
- 未包含生产部署编排；当前为本地开发配置。
