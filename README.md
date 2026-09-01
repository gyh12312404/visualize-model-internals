# 模型与算法内部过程可视化器

`visualize-model-internals` 是一个面向学习、科研、调试和优化的 Codex Skill。它试图回答一个直观但经常很难回答的问题：

> 一个输入进入模型或算法后，内部依次发生了什么，数据或状态怎样变化，最终结果又是怎样得到的？

它不是 EventCLIP 专用工具。EventCLIP 只是第一个真实案例；当前设计同时面向神经网络、传统机器学习、图搜索、迭代优化、信号/图像处理和普通数据流水线。

## 可以用来做什么

- **学习模型或算法**：先看 Archify 全局结构图，再沿一条样本逐步查看内部变化。
- **观察真实数据流**：记录张量、特征、队列、距离、代价、分支选择、循环状态和最终输出。
- **定位问题**：追查 shape、NaN/Inf、错误分支、异常激活、迭代不收敛或结果偏差从哪里开始出现。
- **针对性优化**：结合计时、显存、误差、消融或反事实实验判断应该优化哪个阶段。
- **理解微调效果**：比较冻结/训练模块、Adapter前后、不同权重或配置的中间表征与结果。
- **整理科研结果**：统一展示多 seed、均值、标准差、参考值、失败案例和证据边界。

## 使用条件：需要提供什么

不需要一次把所有材料准备齐。材料越完整，可视化越接近真实运行：

| 层级 | 最少需要 | 可以得到 |
|---|---|---|
| 0 · 需求澄清 | 项目名称、论文或一个想理解的问题 | 目标拆解、材料清单、可行性判断 |
| A · 结构级 | 论文、README、伪代码或源代码之一 | Archify总图、处理步骤、结构示意 |
| B · 结果级 | A + 日志、JSON/CSV结果或输入输出案例 | 结果比较、案例链路、异常线索 |
| C · 真实追踪 | 可运行环境 + 固定样本 + 权重/状态 + 入口 | 真实中间张量、循环状态、分支和逐步变化 |
| D · 验证级 | C + 可重复执行 | 扰动、消融、反事实、faithfulness与性能定位 |

最方便的材料组合是：

1. 论文或设计说明；
2. 源代码仓库与版本；
3. 一个可以稳定复现的输入样本；
4. 模型权重、算法初始状态或配置；
5. 官方推理/运行命令；
6. 已有实验结果或你当前遇到的异常。

如果只有论文或代码，也可以先做可信的结构网站；无法获得的真实数值会明确标为 `unavailable`，不会用合成结果冒充。

## 工作方式：边构建，边修正

这个项目不假设用户一开始就能精确定义最终产品。推荐使用循环：

```text
提出一个最想理解的问题
→ 盘点现有材料
→ 生成最小可信网站
→ 用户实际浏览并指出看不懂或想深入的地方
→ 补一个样本、状态、对照或解释
→ 重新验证与生成
```

因此，第一版网站是“当前证据下最好的解释”，不是永远不变的定稿。

## 网站结构

默认按以下顺序组织，缺数据的章节会自动隐藏：

1. **Archify 全局结构与数据流**：输入、分支、模块、循环、汇合和输出。
2. **当前材料与可观察范围**：哪些已具备，哪些仍缺失。
3. **整体结果与配置比较**：实验曲线、随机种子波动和参考值。
4. **一条样本或案例经历了什么**：真实或明确标注的逐步执行路径。
5. **逐层、逐步或逐次迭代**：Transformer层、搜索轮次、优化状态等。
6. **特征关系或多模态对齐**：仅在项目确实存在时显示。
7. **扰动、消融或反事实验证**。
8. **证据、来源、限制和下一轮问题**。

Archify 不负责创造架构事实，只负责把已经取证的结构表达得更清楚。没有安装 Archify 时会使用内置简化结构图，不阻塞建站。

## 证据标签

网页中的每个主要数值或图形必须属于以下之一：

- `measured`：真实模型、算法或实验直接运行得到；
- `derived`：由真实数据进行PCA、归一化、聚合等数学处理得到；
- `schematic`：用于教学的结构或合成示意；
- `unavailable`：当前材料不足，无法获得。

这能避免把“画得像真的”误认为“模型实际如此”。

## 快速开始

检查一个新项目：

```powershell
python skill/visualize-model-internals/scripts/modelviz.py doctor
python skill/visualize-model-internals/scripts/modelviz.py inspect --repo <项目目录> --output inspection.json
```

从已有标准化数据包一键建站：

```powershell
python skill/visualize-model-internals/scripts/modelviz.py build --bundle examples/eventclip-lite --output output/eventclip-lite/index.html --strict
```

为架构生成 Archify 草案：

```powershell
python skill/visualize-model-internals/scripts/modelviz.py archify-spec --bundle <bundle> --output <architecture.archify.json>
```

真实执行必须先审查适配器，并由用户明确授权：

```powershell
python skill/visualize-model-internals/scripts/modelviz.py init-adapter --repo <项目目录> --output <adapter.py>
python skill/visualize-model-internals/scripts/modelviz.py trace --adapter <adapter.py> --sample-ref <样本> --output <bundle> --allow-execute
```

## 当前泛化边界

- 已有规范化数据时，不依赖具体框架即可建站。
- Python/PyTorch 已支持真实记录器、forward一致性和NPZ导出。
- 普通Python算法可用 `recorder.record(name, value)` 记录循环或分支状态。
- sklearn、OpenCV、C/C++、Java等项目可以先完成结构/结果网站；真实插桩需要项目专用适配器或日志导出。
- 当前不会自动训练、下载权重、修复复杂环境或修改原仓库。
- Attention、热图或高亮步骤不会被默认解释为严格因果结论。

## 示例

- `eventclip-lite`：双编码器、Adapter、图文对齐、实验结果与 Archify 总图。
- `vit-classifier`：没有文本和Adapter的普通ViT，相关空章节自动隐藏。
- `iterative-algorithm`：Dijkstra图搜索，展示队列/距离类迭代状态，证明不依赖神经网络。
- `minimal-bundle`：只有结构和实验结果时的最小建站路径。
- `tests/fixtures/tiny_vit`：真实PyTorch hooks与官方/追踪forward一致性测试。

## 安装与开发

Skill安装目录是：

```text
skill/visualize-model-internals/
```

将该目录复制或安装到 Codex Skills 目录后刷新 Codex。典型触发提示词：

```text
使用 $visualize-model-internals 分析这个项目。先告诉我当前材料能看到内部过程的哪一层，再生成带Archify总图、真实证据标签和逐步数据流的网站；过程中和我一起迭代修正。
```

运行验收：

```powershell
python -m unittest discover -s tests -v
python <skill-creator-path>\scripts\quick_validate.py skill\visualize-model-internals
```

## 隐私与发布

公开版本不应包含原始数据集、模型权重、checkpoint、服务器信息、凭据或个人绝对路径。EventCLIP-lite 只保留脱敏统计、压缩示意和经验证的 Archify HTML。

---

## English summary

`visualize-model-internals` turns the architecture, execution stages, intermediate tensors or algorithm states, decisions, iterations, outputs, and experiment results of a model or algorithm into an offline evidence-labeled interactive explainer. It is not limited to EventCLIP or Transformers. Python and PyTorch have first-class tracing support; other projects can start from architecture/results bundles and add project-specific adapters incrementally.
