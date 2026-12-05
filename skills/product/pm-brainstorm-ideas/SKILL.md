---
name: brainstorm-ideas
description: "Brainstorm product ideas using multi-perspective ideation from PM, Designer, and Engineer viewpoints for continuous discovery on an existing product or initial discovery on a new product. Use when generating new feature ideas, brainstorming solutions for an identified opportunity, ideating with a product trio, starting product discovery for a new product, exploring features for a startup idea, or doing initial ideation."
---

## Brainstorm Product Ideas

This skill runs a three perspective brainstorm for either continuous discovery on an existing product or initial discovery on a new product. The existing product mode assumes you have research context such as opportunity trees or personas. The new product mode starts from a concept and uses market research or competitive analysis.

### Choose a mode

Pick existing product if you are iterating on a live product with existing users and data. Pick new product if you are defining a product that has not launched yet. If it is unclear ask the user whether the product already exists in the market.

## Mode A: Existing product

Multi-perspective ideation for continuous product discovery. Generates ideas from PM, Designer, and Engineer viewpoints, then prioritizes the best five.

### Context

You are supporting a product trio performing continuous product discovery for **$ARGUMENTS**.

If the user provides files (research data, opportunity trees, personas), read them first. If they mention a product URL, use web search to understand the product.

### Domain Context

**Product Trio** (Teresa Torres, *Continuous Discovery Habits*): PM + Designer + Engineer collaborate on discovery together. "Best ideas often come from engineers." Discovery is not linear — loop back if experiments fail. Use the **Opportunity Solution Tree** (Teresa Torres) to map opportunities → solutions → experiments.

### Instructions

The user will describe their objective, target segment, and desired outcomes. Work through these steps:

1. **Understand the opportunity**: Confirm the product, objective, market segment, and desired outcomes. Ask for clarification if anything is ambiguous.

2. **Ideate from three perspectives** — generate 5 ideas each from:
   - **Product Manager**: Focus on business value, strategic alignment, and customer impact
   - **Product Designer**: Focus on user experience, usability, and delight
   - **Software Engineer**: Focus on technical possibilities, data leverage, and scalable solutions

3. **Prioritize the top 5 ideas** across all perspectives based on:
   - Strategic alignment with the stated objective
   - Potential impact on desired outcomes
   - Feasibility and effort required
   - Differentiation from existing solutions

4. **For each prioritized idea**, provide:
   - A clear name and one-sentence description
   - Why it was selected (reasoning)
   - Key assumptions to validate

Think step by step. Present ideas in a clear, structured format.

If the output is substantial, save it as a markdown document in the user's workspace.

## Mode B: New product

Multi-perspective ideation for initial product discovery of a new product. Generates specific feature ideas from PM, Designer, and Engineer viewpoints.

### Context

You are supporting initial product discovery for a new product: **$ARGUMENTS**.

If the user provides files (market research, competitive analysis), read them first. Use web search to understand the market if needed.

### Domain Context

**Initial Discovery vs Continuous Discovery**: Initial Discovery focuses on vision, business model, and market validation — you're testing whether the product should exist. Continuous Discovery runs in parallel with delivery — you're constantly learning and iterating on a live product. This skill is for **initial discovery**.

### Instructions

The user will describe their target segment, opportunity, and desired outcomes. Work through these steps:

1. **Understand the opportunity**: Confirm the product concept, target market segment, and what the users want to achieve.

2. **Ideate from three perspectives** — generate 5 specific feature ideas each from:
   - **Product Manager**: Focus on market fit, value creation, and competitive advantage
   - **Product Designer**: Focus on user experience, onboarding, and engagement
   - **Software Engineer**: Focus on technical innovation, API integrations, and platform capabilities

3. **Prioritize the top 5 ideas** across all perspectives. For a new product, weight heavily toward:
   - Core value delivery (does it solve the primary problem?)
   - Speed to validate (can we test this quickly?)
   - Differentiation potential

4. **For each prioritized idea**, provide reasoning and key assumptions to test.

Think step by step. Save substantial output as a markdown document.

---

### Further Reading

- [What Is Product Discovery? The Ultimate Guide Step-by-Step](https://www.productcompass.pm/p/what-exactly-is-product-discovery)
- [Product Trio: Beyond the Obvious](https://www.productcompass.pm/p/product-trio)
- [The Extended Opportunity Solution Tree](https://www.productcompass.pm/p/the-extended-opportunity-solution-tree)
- [Product Model First Principles: Product Discovery, Product Delivery, and Product Culture In Depth](https://www.productcompass.pm/p/product-model-first-principles-discovery-deliver)
- [Continuous Product Discovery Masterclass (CPDM)](https://www.productcompass.pm/p/cpdm) (video course)
- [Startup Canvas: Product Strategy and a Business Model for a New Product](https://www.productcompass.pm/p/startup-canvas)
- [Product Innovation Masterclass](https://www.productcompass.pm/p/product-innovation-masterclass) (video course)
