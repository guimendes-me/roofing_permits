# Data Engineer Challenge

## Introduction

This challenge is designed to evaluate your ability to work with real-world data pipelines, including ingestion, cleaning, deduplication, enrichment, and data modeling. You will start from a Parquet dataset representing **roofing building permits issued since 2022**, enriched with property assessor attributes.

The final goal is to model this raw data, generating/using unique IDs for different permits, business, owners and properties, implementing a **reproducible and incremental pipeline** to generate tables, following best practices in modern data engineering. Notice that the same business can be spelled in different ways.

---

## What You Must Do

1. **Read the base Parquet file.**
2. **Create a data model** that identifies permits, properties, property owners and businesses.
3. **Run deduplication and cleaning** on roofing activity linked to property attributes.
4. **Build a pipeline** that performs:
   - Cleaning
   - Deduplication
   - Incremental processing (both in data ingestion and data transformations)
   - Reproducibility in any platform
5. **Apply the medallion architecture**:
   - Bronze layer (raw curated)
   - Silver layer (cleaned and deduplicated)

You are free to use any platform, framework, or programming language you prefer to address this challenge. Choose the tools that make you most productive and comfortable.

---

## Bonus Tasks

- Build basic **analytics or a dashboard** (your choice of tool) to visualize results.
- Identify permits that represent **new constructions** (not additions or remodels).

---

## Deliverables

- A **reproducible project** (code, pipeline, instructions).
- Documentation explaining:
  - Data model
  - Pipeline design
  - Cleaning and deduplication strategies
  - Incremental logic
  - How to run the project
- Optional: a lightweight dashboard or notebook with KPIs.

---

## Presentation

- You will present the result in a 1-hour session within 5 business days after receiving this challenge.
- During the presentation you should demonstrate:
  - The pipeline execution and outputs
  - The data model and transformations
  - Your reasoning and design choices
  - Suggested next step improvements

---

## Evaluation Criteria

- Technical clarity and communication
- Problem understanding and ability to justify decisions
- Validation of deliverables (pipeline runs, correct deduplication, reproducibility)
- Documentation quality and project organization

---

✨ Good luck on this challenge! We're excited to see your creativity, problem-solving, and technical skills shine through. Remember, clarity and thoughtful decisions matter as much as the code itself. You've got this 🚀💡💪
