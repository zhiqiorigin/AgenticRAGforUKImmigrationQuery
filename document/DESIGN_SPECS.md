# Memora Design Specifications (视觉设计规范)

> "Modern Academic": 严谨与轻盈的平衡。

## 1. 调色板 (Color Palette)

我们摒弃传统的“科技蓝”，转而采用更具书卷气与人文感的**“纸质 (Papyrus)”**色系，配合高饱和度的强调色。

### High-Fidelity Colors (Tailwind Variables)
```css
:root {
  /* 背景色: 模拟顶级印刷刊物的纸张白，而非刺眼的纯白 #FFFFFF */
  --background: 40 20% 99%; /* #FFFCF9 Warm White */
  --surface: 0 0% 100%;     /* Card Background */
  
  /* 文字色: 极深的炭灰色，比纯黑更护眼 */
  --foreground: 222 47% 11%; /* #0F172A */
  --muted-foreground: 215 16% 47%; /* Caption text */

  /* 品牌主色: 学院紫 (Academic Violet) - 象征智慧与神秘 */
  --primary: 262 83% 58%; /* #8B5CF6 */
  --primary-foreground: 210 40% 98%;

  /* 辅助色: 用于 PDF 高亮与标记 */
  --highlight-yellow: 48 96% 89%; /* Marker style */
  --highlight-purple: 262 83% 96%; /* Selection style */
}
```

## 2. 核心界面线框图 (Wireframes)

### 2.1 主工作台 (Main Dashboard)
> **设计目标**: 极简。用户进来不应该看到复杂的 Dashboard 报表，而是类似 Google 的“搜索+推荐”中心。

```text
+-------------------------------------------------------------+
| [Logo] Memora          [Search Papers...]        (Avatar)   |
+-------------------------------------------------------------+
|                                                             |
|           Good Morning, Researcher.                         |
|           Let's continue your study on "Transformer".       |
|                                                             |
|  [ Recent Activity ]                                        |
|  +---------------------+  +---------------------+           |
|  | [PDF Icon]          |  | [PDF Icon]          |           |
|  | Attention Is All... |  | BERT: Pre-training..|           |
|  | ................... |  | ................... |           |
|  | Last opened 2h ago  |  | Added yesterday     |           |
|  +---------------------+  +---------------------+           |
|                                                             |
|  [ Your Knowledge Bases ]                                   |
|  +-----------+  +-----------+  +-----------+                |
|  | 🧠 AI/ML  |  | ⚖️ Law   |  | ✚ Create  |                |
|  | 12 files  |  | 5 files   |  |           |                |
|  +-----------+  +-----------+  +-----------+                |
|                                                             |
+-------------------------------------------------------------+
```

### 2.2 沉浸式研读页 (Immersive Split-Reader)
> **设计目标**: 分屏交互的核心。左侧是具有“呼吸感”的 AI 助手，右侧是“清爽”的阅读器。中间的分隔条需要极其灵动。

```text
+----------------------+ | +------------------------------------+
|  Chat Assistant (30%)| | |  PDF Reader (70%)                  |
|                      | | |  [Toolbar: Zoom | Outline | View]  |
| (User Bubble)        | | |                                    |
| Summarize Pg 3.      | | |  +-----------------------------+   |
|                      |<=>|  | Title: Attention Is All...  |   |
| (AI Bubble)          | | |  |                             |   |
| Based on [Pg 3][1],  | | |  | The dominant sequence       |   |
| the model proposes...| | |  | transduction models are     |   |
|                      | | |  | based on complex RNNs...    |   |
| [1] citation card    | | |  | [Highlight Layer: Yellow]   |   |
|  -> click to jump    | | |  |                             |   |
|                      | | |  +-----------------------------+   |
|                      | | |                                    |
| [Input Box.........] | | |  [Floating Action]               |
+----------------------+ | +------------------------------------+
```

## 3. 关键微交互 (Micro-Interactions)

### 3.1 引用跳转 (Citation Jump)
*   **触发**: 用户点击 Chat 气泡中的 `[1]` 小角标。
*   **动画**:
    1.  右侧 PDF Reader 平滑滚动 (Smooth Scroll) 到目标页。
    2.  目标段落出现一个 **"Ripple Effect" (水波纹扩散)** 动画，由中心向外扩散淡出，吸引眼球但随后消失，不遮挡阅读。
    3.  段落保持底色高亮。

### 3.2 思考中的 AI (Thinking State)
*   **传统**: 一个 `...` 在跳动。
*   **Memora**: 
    -   Chat 输入框上方出现一行半透明的小字: *"Reading Page 3..."*, *"Analyzing Table 2..."*。
    -   这些状态随着后端 SSE 事件实时变动，让用户感觉 AI 真的在“看”书。

### 3.3 玻璃拟态卡片 (Glassmorphism Cards)
*   **应用**: 所有的浮动面板（如选中文本弹出的 Explain 菜单）。
*   **样式**:
    ```css
    .glass-panel {
      background: rgba(255, 255, 255, 0.7);
      backdrop-filter: blur(12px);
      border: 1px solid rgba(255, 255, 255, 0.5);
      box-shadow: 0 8px 32px rgba(0, 0, 0, 0.05);
    }
    ```

## 4. 字体排印 (Typography)

*   **Display (标题)**: `Playfair Display` (Serif) - 优雅、经典，用于着陆页大标题。
*   **UI (界面)**: `Inter` 或 `SF Pro` - 清晰、中性，用于按钮、侧边栏。
*   **Reading (正文)**: `Merriweather` - 专为屏幕阅读优化的高 x-height 衬线体，长时间阅读不累。
*   **Code/Math (公式)**: `JetBrains Mono` - 确保 LaTeX 源码对齐清晰。
