# Shape Detection and Deletion Logic

## Overview
This document describes the mathematical logic for detecting and removing connection boxes (small rectangles/squares) from SVG files while preserving functional blocks, text labels, and page borders.

## Core Principle
**Remove any shape $S$ that has polyline connections UNLESS it contains text or is a major container.**

---

## Simple Explanation (Non-Technical)

### What does this algorithm do?
Imagine you have a circuit diagram or flowchart with:
- **Big boxes** (functional blocks like "Input", "Output", "ProcessingUnit")
- **Small boxes** (connection points between lines)
- **Lines** (connections/wires between blocks)
- **Text labels** (names and descriptions)

**Goal:** Remove ONLY the small connection boxes, keep everything else.

### How does it work? (5 Simple Steps)

1. **Find the page border**
   - Look at all shapes and find the biggest one
   - This is our "canvas" or "drawing area"

2. **Ignore giant shapes**
   - If a shape is 80% or bigger than the page → it's a border or container, skip it

3. **Look for connected shapes**
   - Only consider shapes that have lines touching them
   - If no lines touch it → leave it alone

4. **Protect shapes with text**
   - If text is inside the shape or very close to it (within 10 pixels) → keep the shape
   - This protects labeled boxes like "TanBlk_Input"

5. **Protect big containers**
   - If a shape is huge (>250 pixels) AND contains many other shapes (10+) → it's a functional block, keep it
   - Otherwise, if it has connections → remove it (fill with black)

### Real-World Analogy
Think of cleaning up a messy electrical wiring diagram:
- **Keep:** The main electrical boxes (breaker panel, outlets)
- **Keep:** All the wire labels ("220V", "Ground")
- **Remove:** The tiny junction boxes where wires meet
- **Keep:** The wall (page border)

The algorithm automatically knows the difference!

---

## Mathematical Definitions

### 1. Shape Properties
For each shape $S_i$ in the SVG:
- $(x_i, y_i)$ = top-left corner coordinates
- $w_i$ = width
- $h_i$ = height
- $A_i = w_i \times h_i$ = area

### 2. Transform Matrix
Accumulated transformation matrix for shape $S$ with parent elements:
$$T_{total} = T_{parent_n} \cdot T_{parent_{n-1}} \cdot \ldots \cdot T_{parent_1} \cdot T_{self}$$

Applied to get absolute coordinates:
$$\begin{bmatrix} x' \\ y' \end{bmatrix} = T_{total} \cdot \begin{bmatrix} x \\ y \\ 1 \end{bmatrix}$$

### 3. Connection Detection
For shape $S$ and polyline $P$ with points $\{p_1, p_2, \ldots, p_n\}$:

**Dynamic tolerance:**
$$\tau = \max(10, \min(w, h) \times 0.1)$$

**Connection exists if:**
$$\exists p_j \in P : \min_{edge \in Edges(S)} distance(p_j, edge) \leq \tau$$

Where $Edges(S) = \{top, bottom, left, right\}$

---

## Filtering Pipeline

### Stage 1: Page Border Detection
Find the largest shape as page border:
$$S_{page} = \arg\max_{S_i \in Shapes} A_i$$

**Filter:** Skip $S_{page}$ and shapes where:
$$w > 0.8 \times w_{page} \quad \text{OR} \quad h > 0.8 \times h_{page}$$

### Stage 2: Minimum Size Filter
**Skip shapes where:**
$$w < 3 \quad \text{AND} \quad h < 3$$

### Stage 3: Connection Requirement
**Skip shapes where:**
$$\nexists P \in Polylines : connected(S, P)$$

Shape must have at least one polyline connection to be considered.

### Stage 4: Text Protection

#### 4a. Centered Text
Check if text $T$ with coordinates $(t_x, t_y)$ is in the middle 60% area:

$$inner\_margin_x = 0.2 \times w$$
$$inner\_margin_y = 0.2 \times h$$

**Protected if:**
$$(x + inner\_margin_x \leq t_x \leq x + w - inner\_margin_x)$$
$$\text{AND}$$
$$(y + inner\_margin_y \leq t_y \leq y + h - inner\_margin_y)$$

#### 4b. Proximity Text
Check if text is near (above/below) the shape:

**Protected if:**
$$|t_y - y| \leq 10 \quad \text{OR} \quad |t_y - (y + h)| \leq 10$$
$$\text{AND}$$
$$(x - 5 \leq t_x \leq x + w + 5)$$

### Stage 5: Major Container Protection
For shape $S$ with dimensions $(w, h)$:

**Count contained shapes:**
$$N_{contained} = |\{S_j : S_j \text{ inside } S \text{ AND } (w_j > 10 \text{ OR } h_j > 10)\}|$$

**Protected if:**
$$w > 250 \quad \text{AND} \quad h > 250 \quad \text{AND} \quad N_{contained} \geq 10$$

Shape $S_j$ is inside $S$ with 20px margin if:
$$x + 20 \leq x_j \quad \text{AND} \quad x_j + w_j \leq x + w - 20$$
$$\text{AND}$$
$$y + 20 \leq y_j \quad \text{AND} \quad y_j + h_j \leq y + h - 20$$

---

## Decision Formula

For each shape $S$:

$$
Remove(S) = \begin{cases}
\text{TRUE} & \text{if } Connected(S) = \text{TRUE} \\
& \text{AND } HasText(S) = \text{FALSE} \\
& \text{AND } IsMajorContainer(S) = \text{FALSE} \\
& \text{AND } S \neq S_{page} \\
& \text{AND } \neg(w > 0.8w_{page} \text{ OR } h > 0.8h_{page}) \\
\text{FALSE} & \text{otherwise}
\end{cases}
$$

---

## Key Properties

1. **Genericity**: Works for any SVG size/structure since filtering is relative to $S_{page}$

2. **No arbitrary thresholds**: Minimum size (3px) and container size (250px, 10 shapes) are the only fixed values

3. **Connection-driven**: Only shapes with polylines are candidates for removal

4. **Text-aware**: Protects both centered and nearby text labels

5. **Container-aware**: Preserves large functional blocks while removing small connection boxes

---

## Edge Cases Handled

- **Nested transforms**: Full matrix multiplication chain
- **Composite shapes**: Each path element analyzed independently  
- **Various connection counts**: Works with 1, 2, 3, or 4 edge connections
- **Thin vs wide shapes**: Dynamic tolerance $\tau$ adapts to shape size
- **Text positioning**: Handles both centered and adjacent text labels

---

## Algorithm Complexity

- **Time**: $O(n \times m)$ where $n$ = shapes, $m$ = polylines
- **Space**: $O(n)$ for shape storage
- **Transform computation**: $O(d)$ per shape where $d$ = DOM depth

---

## Output

Shapes meeting removal criteria are filled with:
```xml
<rect fill="black" stroke="none" ... />
```

All other elements (polylines, text, protected shapes) remain unchanged.
