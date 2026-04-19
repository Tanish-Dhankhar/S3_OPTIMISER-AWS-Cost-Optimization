# S3_OPTIMISER - AWS Cost Optimization & FinOps Pipeline

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![AWS](https://img.shields.io/badge/AWS-Cost%20Explorer-orange.svg)](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/)
[![Gemini AI](https://img.shields.io/badge/Gemini-AI%20Analysis-green.svg)](https://ai.google.dev/gemini)
[![Gradio](https://img.shields.io/badge/Gradio-Web%20UI-purple.svg)](https://gradio.app/)

A FinOps pipeline that integrates AWS Cost Explorer data with Google Gemini AI to provide actionable cost optimization recommendations for your AWS infrastructure.

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Components](#components)
- [Examples](#examples)

## Overview

S3_OPTIMISER helps teams reduce their AWS spending by relying on data-driven analysis and AI-assisted recommendations. It extracts billing data, reviews usage patterns, and suggests specific optimizations along with projected savings. 

This tool is particularly useful for DevOps engineers, cloud architects, and FinOps practitioners who want a streamlined way to look at cost anomalies and potential savings without manually digging through Cost Explorer.

## Key Features

- **Cost Analysis**: Break down costs by AWS service (EC2, S3, RDS, etc.), region, instance type, or tags.
- **AI-Powered Insights**: Uses Gemini AI to analyze spending trends, assess implementation risks, and evaluate the effort needed for specific changes.
- **Actionable Reporting**: Provides a summary of potential savings, quick wins for immediate impact, and a step-by-step action plan.
- **Web Interface**: Includes a Gradio-based web UI to interactively configure parameters and review results.

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   AWS Cost      │    │   Data          │    │   Gemini AI     │
│   Explorer      │───▶│   Processing    │───▶│   Analysis      │
│   API           │    │   & Partitioning│    │   Engine        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │   JSON Data     │    │   Optimization  │
                       │   Storage       │    │   Reports       │
                       └─────────────────┘    └─────────────────┘
                                │                        │
                                └──────────┬─────────────┘
                                           ▼
                                  ┌─────────────────┐
                                  │   Gradio Web    │
                                  │   Interface     │
                                  └─────────────────┘
```

## Prerequisites

- **Python**: 3.8 or higher
- **Network**: Internet access to run AWS and Gemini API calls
- **AWS Requirements**: 
  - Active AWS account with Cost Explorer API enabled
  - AWS Access Key ID & Secret Access Key with Cost Explorer read access (`ce:GetCostAndUsage`, `ce:GetDimensionValues`, etc.)
- **Gemini AI**: Valid Gemini API key

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/arshit-arora/AWS-Bill-Optimisation-POC.git
   cd AWS-Bill-Optimisation-POC
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   Create a `.env` file in the project root:
   ```env
   # AWS Configuration
   AWS_ACCESS_KEY_ID=your_aws_access_key_id
   AWS_SECRET_ACCESS_KEY=your_aws_secret_access_key
   AWS_DEFAULT_REGION=us-east-1

   # Gemini AI Configuration
   GEMINI_API_KEY=your_gemini_api_key
   ```

## Configuration

In `OPTIMISER_GR.PY` or when using the modules programmatically, you can adjust parameters like:
- **Analysis Period**: How far back you want to look (e.g., 30 days recommended).
- **Minimum Data Points**: Set a baseline to skip analysis for inactive services.
- **Minimum Cost Threshold**: Filter out services under a certain spend limit.

## Usage

### Method 1: Gradio Web Interface
Run the interface locally to configure your run and view outputs in real-time.
```bash
python OPTIMISER_GR.PY
```

### Method 2: Command Line
You can run the extraction and analysis scripts separately if you prefer working via CLI or integrating into other pipelines.

1. Run Data Extraction:
   ```bash
   python FETCHER.PY
   ```
2. Run Cost Analysis:
   ```bash
   python ANALYSER.PY
   ```
The output reports will be saved to the `reports/` directory.

## Components

- `FETCHER.PY`: Connects to AWS Cost Explorer API, processes the raw data, and writes the JSON partitions.
- `ANALYSER.PY`: Handles the AI-based assessment. Reads partitioned data, queries Gemini with specific context prompts, and generates the final recommendations.
- `OPTIMISER_GR.PY`: The Gradio frontend for setting parameters and tracking the pipeline visually.
- `prompts.py`: Stores the system instructions and formatting rules used to guide Gemini's analysis.

## Examples

If you have high EC2 costs in an environment, the analysis report might highlight that you have over-provisioned instances and suggest converting non-production workloads to Spot instances. It will typically provide the expected monthly savings, the level of effort required to make the change, and a direct breakdown of immediate next steps.

---
*Optimize your AWS costs with intelligence and precision.*