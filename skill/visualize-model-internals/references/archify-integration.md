# Archify 集成规范

## 目标

把全局结构图放在网站最前面，让读者先理解完整输入→输出路径，再进入逐步数据和实验细节。

## 有 Archify Skill 时

1. 从真实代码、配置或明确标注的示意关系生成 `architecture.json`。
2. 运行 `modelviz archify-spec` 生成候选规范，或根据复杂分支手工编写 Archify JSON。
3. 阅读并遵守 Archify Skill；使用 `showcase` 质量档。
4. 依次执行 Archify `validate`、`deliver` 和 `visual-check`。
5. 人工查看明暗截图。自动 `visualReview: pending` 不等于人工通过。
6. 在manifest声明：

```json
{
  "architecture_diagram": {
    "path": "assets/architecture.archify.html",
    "format": "archify-html",
    "evidence": "derived"
  }
}
```

7. 重新 `seal` bundle。网站会把Archify HTML嵌入sandboxed iframe；简化节点证据仍来自 `architecture.json`。

## 没有 Archify 时

- 保留内置简化结构图，不阻塞建站。
- 可生成 Archify JSON 草案供之后补渲染。
- 不得把未经Archify门禁验证的草案声称为showcase成品。

## 证据原则

Archify负责表达和交互，不创造架构事实。图中每条关系必须能追溯到代码、配置、论文/伪代码，或明确标为 `schematic` 的教学假设。
