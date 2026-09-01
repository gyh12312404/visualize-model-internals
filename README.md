# 模型与算法内部过程可视化器

`visualize-model-internals` 是一个面向学习、科研、调试和优化的 Codex Skill。它把模型或算法的**全局结构、真实执行过程、中间数据、决策依据和实验结果**整理成可离线打开的交互式解释网站。

> 一个输入进入模型或算法后，内部依次发生了什么？数据或状态怎样变化？最终结果又是怎样得到的？

它不局限于 EventCLIP。EventCLIP 只是第一个真实案例；目前也支持普通 ViT、双编码器、Adapter、分类器和可插桩的 Python 迭代算法，并为其他项目保留独立适配器接口。

## 导航

- [一分钟开始](#一分钟开始)
- [适合什么项目](#适合什么项目)
- [需要准备哪些材料](#需要准备哪些材料)
- [安装方法](#安装方法)
- [仓库里有什么](#仓库里有什么)
- [工作方式](#工作方式边构建边修正)
- [网站会展示什么](#网站会展示什么)
- [安全与科研边界](#安全与科研边界)
- [开发与验收](#开发与验收)

## 一分钟开始

### 1. 安装 Skill

在 Codex 中直接说（推荐，尤其适合私有仓库）：

```text
使用 $skill-installer 从私有 GitHub 仓库 gyh12312404/visualize-model-internals 安装其中的 visualize-model-internals Skill。
```

也可以在已经登录 GitHub 的终端中安装：

```powershell
npx skills add https://github.com/gyh12312404/visualize-model-internals/tree/main/skill/visualize-model-internals --global --agent codex
```

### 2. 刷新 Codex 后开始使用

```text
使用 $visualize-model-internals 分析当前项目。先只读盘点材料并告诉我能可靠地看到内部过程的哪一层，再生成带全局架构图、证据标签和逐步数据流的网站。未经我授权不要运行模型、下载数据或修改原仓库。
```

Skill 的第一步应当是输出**材料清单与能力矩阵**，而不是直接训练、下载权重或编造缺失结果。

## 适合什么项目

- **学习模型或算法**：先看置顶的 Archify 全局结构图，再沿一条样本查看内部变化。
- **观察真实数据流**：记录张量、特征、队列、距离、代价、分支选择、循环状态和输出。
- **定位问题**：追查 shape、NaN/Inf、错误分支、异常激活、迭代不收敛或结果偏差从哪里出现。
- **针对性优化**：结合计时、显存、误差、消融或反事实实验判断应该优化哪个阶段。
- **理解微调效果**：比较冻结/训练模块、Adapter 前后、不同权重或配置的中间表征。
- **整理科研结果**：统一展示多 seed、均值、标准差、参考值、失败案例和证据边界。

首版重点支持 Python/PyTorch，以及 Transformer、ViT、CLIP、双编码器、Adapter、分类和图文对齐任务。已有规范化结果时，网页生成本身不依赖模型框架。

## 需要准备哪些材料

不需要一次准备齐全。材料越完整，可视化越接近真实运行：

| 就绪层级 | 最少需要 | 可以可靠得到 |
|---|---|---|
| 0 · 需求澄清 | 项目名称、论文或一个想理解的问题 | 目标拆解、材料清单、可行性判断 |
| A · 结构级 | 论文、README、伪代码或源代码之一 | Archify 总图、处理步骤、结构示意 |
| B · 结果级 | A + 日志、JSON/CSV 结果或输入输出案例 | 结果比较、案例链路、异常线索 |
| C · 真实追踪 | 可运行环境 + 固定样本 + 权重/状态 + 入口 | 真实中间张量、循环状态、分支和逐步变化 |
| D · 验证级 | C + 可重复执行 | 扰动、消融、反事实、faithfulness 与性能定位 |

最理想的材料组合是：

1. 论文、设计说明或想重点理解的问题；
2. 源代码仓库及明确版本；
3. 一个可以稳定复现的输入样本；
4. 模型权重、算法初始状态或配置；
5. 官方推理/运行命令；
6. 已有实验结果或当前异常。

只有论文或代码也能先生成可信的结构网站；缺失的真实数值会标为 `unavailable`，不会用合成结果冒充。

## 安装方法

仓库目前是私有仓库。安装前请先确认当前 GitHub 账号拥有访问权限；优先使用 GitHub CLI 的登录状态或既有 Git 凭据，**不要把访问令牌直接写进命令或聊天记录**。

### 方法 A：让 Codex 安装（推荐）

```text
使用 $skill-installer 从私有 GitHub 仓库 gyh12312404/visualize-model-internals 安装其中的 visualize-model-internals Skill。
```

这种方式适合不想手动处理目录的使用者，Codex 会读取仓库并安装实际 Skill 子目录。

### 方法 B：Agent Skills CLI 直接安装

全局安装给当前用户的 Codex：

```powershell
npx skills add https://github.com/gyh12312404/visualize-model-internals/tree/main/skill/visualize-model-internals --global --agent codex
```

只安装到当前项目：

```powershell
npx skills add https://github.com/gyh12312404/visualize-model-internals/tree/main/skill/visualize-model-internals --agent codex
```

先查看仓库中可发现的 Skill，不安装：

```powershell
npx skills add gyh12312404/visualize-model-internals --list
```

CLI 默认优先使用符号链接，并在不支持时回退为复制。Codex 的项目级 Skill 通常位于 `.agents/skills/`，全局 Skill 位于用户目录下的 `.codex/skills/`。

### 方法 C：克隆后从本地路径安装

```powershell
git clone https://github.com/gyh12312404/visualize-model-internals.git
Set-Location visualize-model-internals
$skillPath = (Resolve-Path '.\skill\visualize-model-internals').Path
npx skills add "$skillPath" --global --agent codex
```

这种方式方便先审查 `SKILL.md`、脚本和参考规范，再决定是否安装。Windows 下这里特意使用绝对路径；当前 Agent Skills CLI 可能把 `.\skill\...` 形式的相对路径误判为远程仓库地址。

### 方法 D：手动复制

Windows PowerShell：

```powershell
$userProfile = [Environment]::GetFolderPath('UserProfile')
$skillDest = Join-Path $userProfile '.codex\skills\visualize-model-internals'
Copy-Item -Recurse -Force '.\skill\visualize-model-internals' $skillDest
```

Linux / macOS：

```bash
cp -R skill/visualize-model-internals ~/.codex/skills/visualize-model-internals
```

完成后刷新或重启 Codex。

### 验证安装

确认安装目标中存在 `visualize-model-internals/SKILL.md`，然后在一个新任务中输入：

```text
使用 $visualize-model-internals 只读检查这个项目，并输出材料清单、就绪层级和能力矩阵。
```

正确行为是先说明“现在能观察什么、还缺什么、下一步是否需要授权”，而不是立即执行高成本操作。

### 更新与卸载

通过 Agent Skills CLI 安装时：

```powershell
npx skills update visualize-model-internals --global
npx skills remove --global visualize-model-internals
```

若使用本地克隆，先 `git pull`，再重新执行本地路径安装命令。手动复制的版本则需要手动覆盖或移除对应目录。

## 仓库里有什么

| 路径 | 用途 | 普通使用者需要关注吗 |
|---|---|---|
| `skill/visualize-model-internals/` | **真正可安装的 Skill 包** | 是 |
| `examples/` | EventCLIP、ViT、迭代算法和最小数据包示例 | 按需 |
| `tests/` | schema、渲染、hook 和一致性测试 | 否 |
| `output/` | 本地生成的网站与检查产物，不作为 Skill 安装内容 | 否 |
| `README.md` / `pyproject.toml` | 项目说明与开发配置 | 开发者 |

```text
visualize-model-internals/
├── README.md
├── LICENSE
├── pyproject.toml
├── skill/
│   └── visualize-model-internals/     # 唯一需要安装的目录
│       ├── SKILL.md                    # Codex 工作流与触发规则
│       ├── agents/
│       │   └── openai.yaml             # Codex 展示元数据
│       ├── scripts/                    # inspect/trace/validate/render 内核
│       ├── references/                 # schema、适配器和科研证据规范
│       └── assets/
│           └── site-template/          # 离线交互网站模板
├── examples/
│   ├── eventclip-lite/                 # 双编码器与 Adapter 示例
│   ├── vit-classifier/                 # 普通 ViT 示例
│   ├── iterative-algorithm/            # 非神经网络迭代算法示例
│   └── minimal-bundle/                 # 只有结构与结果的最小示例
└── tests/
    └── fixtures/
        └── tiny_vit/                    # 真实 PyTorch hook 测试夹具
```

根目录的 README、测试和示例用于开发与理解，不会污染 Skill 运行时上下文。

## 工作方式：边构建，边修正

这个项目不要求用户一开始就精确定义最终产品。推荐循环是：

```text
提出一个最想理解的问题
→ 只读盘点现有材料
→ 生成最小可信网站
→ 用户浏览并指出看不懂或想深入的地方
→ 补一个样本、状态、对照或解释
→ 重新验证与生成
```

因此，第一版网站是“当前证据下最好的解释”，不是不可修改的定稿。Skill 会优先制作一个可讨论的最小版本，再和使用者逐轮收敛。

## 网站会展示什么

默认按以下顺序组织，缺少数据的章节会隐藏，而不是显示空面板：

1. **Archify 全局架构与数据流**：置于网站开头，解释输入、模块、分支、循环、汇合和输出。
2. **当前材料与可观察范围**：哪些已经具备，哪些仍缺失。
3. **整体结果与配置比较**：实验曲线、随机种子波动和参考值。
4. **一条样本经历了什么**：真实或明确标注的逐步执行路径。
5. **逐层、逐步或逐次迭代**：Transformer 层、搜索轮次、优化状态等。
6. **特征关系或多模态对齐**：仅在项目确实存在时显示。
7. **扰动、消融或反事实验证**。
8. **证据、来源、限制和下一轮问题**。

Archify 只负责把已经从论文、代码和配置中取证的结构表达清楚，不负责创造架构事实。没有安装 Archify 时，生成器使用内置简化架构图，不阻塞建站。

### 统一证据标签

网页中的每个主要数值或图形必须属于以下之一：

- `measured`：真实模型、算法或实验直接运行得到；
- `derived`：由真实数据经 PCA、归一化、聚合等数学处理得到；
- `schematic`：用于教学的结构或合成示意；
- `unavailable`：当前材料不足，无法获得。

这能避免把“画得像真的”误认为“模型实际如此”。

## 命令行快速参考

检查环境与项目：

```powershell
python skill/visualize-model-internals/scripts/modelviz.py doctor
python skill/visualize-model-internals/scripts/modelviz.py inspect --repo <项目目录> --output inspection.json
```

从已有标准化数据包建站：

```powershell
python skill/visualize-model-internals/scripts/modelviz.py build --bundle examples/eventclip-lite --output output/eventclip-lite/index.html --strict
```

生成 Archify 架构草案：

```powershell
python skill/visualize-model-internals/scripts/modelviz.py archify-spec --bundle <bundle> --output <architecture.archify.json>
```

真实执行必须先审查适配器，并由用户明确授权：

```powershell
python skill/visualize-model-internals/scripts/modelviz.py init-adapter --repo <项目目录> --output <adapter.py>
python skill/visualize-model-internals/scripts/modelviz.py trace --adapter <adapter.py> --sample-ref <样本> --output <bundle> --allow-execute
```

## 当前泛化边界与兼容性

| 环境/项目 | 当前支持情况 |
|---|---|
| Codex Desktop / CLI | 主要目标环境，支持 Skill 工作流、适配器和网站生成 |
| 兼容 Agent Skills 规范的其他客户端 | 可安装核心 Skill；`agents/openai.yaml` 等 Codex 元数据可能被忽略 |
| Python / PyTorch | 一等支持真实记录器、forward 一致性和 NPZ 导出 |
| 普通 Python 算法 | 可通过 `recorder.record(name, value)` 记录循环、分支和状态 |
| sklearn / OpenCV / C++ / Java 等 | 可先做结构与结果网站；真实插桩需要专用适配器或日志导出 |
| 只有论文、代码或结果 | 使用 architecture-only / results-only 模式，明确显示能力缺口 |

当前不会自动训练、下载权重、修复复杂 CUDA 环境或修改原仓库。Attention、热图或高亮步骤也不会被默认解释为严格因果结论。

## 示例

- `eventclip-lite`：双编码器、Adapter、图文对齐、实验结果与 Archify 总图。
- `vit-classifier`：没有文本和 Adapter 的普通 ViT，相关空章节自动隐藏。
- `iterative-algorithm`：Dijkstra 图搜索，展示队列和距离等迭代状态，证明不依赖神经网络。
- `minimal-bundle`：只有结构和实验结果时的最小建站路径。
- `tests/fixtures/tiny_vit`：真实 PyTorch hooks 与官方/追踪 forward 一致性测试。

## 安全与科研边界

Skill 和脚本本质上是可执行代码。安装前应先审查 `SKILL.md` 与 `scripts/`；用于重要研究前，应先在固定样本上运行冒烟测试。

- 默认只读检查原仓库，适配器和输出写入独立目录。
- 默认不训练、不下载权重、不修改实验配置。
- 执行模型、使用 GPU 或产生明显副作用前，需要用户明确授权。
- 官方 forward 与追踪 forward 不一致时，门禁会阻止扩大样本规模。
- 公开包不得包含原始数据、受限权重、checkpoint、服务器信息、凭据或个人绝对路径。
- `measured`、`derived`、`schematic` 和 `unavailable` 不得混淆。
- Attention 或 saliency 未经额外验证，不得声称具有严格因果忠实性。

## 开发与验收

从仓库根目录运行：

```powershell
python -m unittest discover -s tests -v
python <skill-creator-path>\scripts\quick_validate.py skill\visualize-model-internals
```

首版的开发验收同时覆盖：最小 bundle、EventCLIP-lite、普通 ViT、非神经网络迭代算法、缺失 checkpoint、错误 forward、Windows/Linux 路径、明暗主题、窄屏和离线打开。

## 设计参考与致谢

README 的信息架构和安装说明参考了以下成熟项目的公开实践：

- [Anthropic Skills](https://github.com/anthropics/skills)：Skill 包边界、渐进式披露与基础结构。
- [Vercel Agent Skills CLI](https://github.com/vercel-labs/skills)：多种安装、私有仓库、更新与卸载方式。
- [GitHub Awesome Copilot](https://github.com/github/awesome-copilot)：资源导航和面向使用者的仓库说明。
- [VoltAgent Awesome Agent Skills](https://github.com/VoltAgent/awesome-agent-skills)：客户端兼容性与安装安全提示。
- [Hugging Face Upskill](https://github.com/huggingface/upskill)：Quick Start、质量门禁与示例组织。

这些项目提供的是组织方式参考；本仓库的科研证据分级、统一 bundle、真实追踪门禁和解释网站工作流为本项目自己的实现。

---

## English summary

`visualize-model-internals` turns a model or algorithm's architecture, execution stages, intermediate tensors or states, decisions, iterations, outputs, and experiment results into an offline, evidence-labeled interactive explainer. It is not limited to EventCLIP or Transformers. Python and PyTorch have first-class tracing support; other projects can begin with architecture/results bundles and add project-specific adapters incrementally.

Install the Skill directly with an Agent Skills-compatible CLI:

```bash
npx skills add https://github.com/gyh12312404/visualize-model-internals/tree/main/skill/visualize-model-internals --global --agent codex
```

The README is intentionally Chinese-first; English documentation will remain a concise secondary entry point until the internal pilot is complete.
