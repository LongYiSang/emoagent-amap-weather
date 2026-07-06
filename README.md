# EmoAgent 高德天气插件

这是一个 EmoAgent 进程插件，用高德开放平台 Web 服务天气 API 提供只读天气查询工具。

## 基本信息

- 插件 ID：`com.longyisang.amap-weather`
- 当前版本：`0.1.3`
- Runtime：`managed_python_process`
- 工具：`weather`
- 权限能力：`tool.register`、`plugin.kv`

`weather` 工具会读取插件私有 KV 中的 `settings` 配置，调用高德天气接口，并返回适合 LLM 直接使用的结构化天气结果。

## 设置项

插件在 `emo_plugin.yaml` 中声明了 `settings.schema`，EmoAgent 会在插件详情页自动渲染设置表单。保存后，Host 会把配置写入插件私有 KV 的 `settings` key。

需要填写：

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `amap_key` | 是 | 高德开放平台 Web 服务 Key。表单中以 password input 显示，但不表示加密存储。 |
| `city_adcode` | 是 | 默认城市 adcode，例如北京东城区 `110101`。 |
| `extensions` | 否 | 默认查询类型，`base` 为实时天气，`all` 为天气预报；默认 `base`。 |

等价 JSON 如下：

```json
{
  "amap_key": "your amap web service key",
  "city_adcode": "110101",
  "extensions": "base"
}
```

## 安装

在 EmoAgent 插件管理页选择“安装本地包”，填写本仓库目录路径，例如：

```text
D:\Dev\Project\Agent\emoagent-amap-weather
```

也可以通过 API 安装：

```http
POST /api/plugins/install/local
{"path":"../emoagent-amap-weather"}
```

如果本地已经安装过旧版本，当前 manifest 版本是 `0.1.3`，可以作为新版本安装，避免和已存在的 `0.1.0` / `0.1.1` / `0.1.2` 包冲突。

## 启用授权

启用插件时使用以下 grant：

```json
{"tier":"runtime_safe","capabilities":["tool.register","plugin.kv"]}
```

启用后确认插件状态为 `running`，然后在插件详情页填写并保存设置。

## 使用方式

聊天中直接询问天气即可，例如：

```text
今天北京东城区天气怎么样？
```

插件工具默认 `invocation_policy=auto`，属于只读天气查询，正常情况下不需要逐次审批。

## 本地测试

```powershell
uv lock --check --project .
python -m unittest discover -s tests
```

## 注意事项

- 本插件只负责调用高德天气 API，不保存查询历史。
- `amap_key` 存在插件私有 KV 中，`secret: true` 只影响前端输入框展示，不代表加密或 secret vault。
- `city_adcode` 默认值来自设置；单次工具调用也可以传入 `city_adcode` 和 `extensions` 覆盖默认配置。
