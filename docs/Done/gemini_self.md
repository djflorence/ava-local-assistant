# **AVA PC Control and Consciousness Plans**

This document provides a focused overview of the "PC Control Roadmap" and the "Consciousness & Self-Awareness Final Plan," which together form the foundation for AVA's ability to safely interact with a user's system and build a consistent persona.

## **1\. PC Control Roadmap (v0.5.0)**

This plan outlines the strategy for evolving AVA from a conversational partner into a **Windows-native agent** capable of controlling the PC. The core design is built around a "safety-first" philosophy.

* **Centralized Control via the Runner:** The plan introduces a **Runner** service, which is the sole entry point for all system-level actions (e.g., running apps, writing files, editing the registry). This acts as a protective broker, preventing direct, unmonitored code execution.  
* **Phased Rollout:** The plan is organized in phases, starting with a basic Runner that can safely read and write files in approved workspaces, and progressively adding more advanced capabilities like UI automation and time-boxed admin tasks.  
* **Robust Safety Features:** The plan's strength lies in its extensive guardrails, including:  
  * **Maker–Checker:** A soft-gate that requires explicit user confirmation for any risky action.  
  * **Undo Everything:** A journalizing feature that allows file and registry changes to be rolled back.  
  * **Panic Hotkey:** An instant, physical control for the user to halt all of AVA's actions.  
* **Auditable Manifests:** A YAML manifest defines a strict policy for what AVA is allowed to do, enforcing the principle of **least privilege by default**.

## **2\. Consciousness & Self-Awareness Final Plan (v3)**

This plan focuses on building AVA's internal cognitive framework to give her a more consistent and believable persona. It introduces the scaffolding for identity, learning, and emotional awareness.

* **Identity Continuity:** This is the core goal, achieved by consistently referencing key information and maintaining a stable "Style Fingerprint" based on the user's preferences.  
* **Reflection → Memory:** AVA performs a form of reflection on a per-turn basis to learn and distill key memories. This process is budgeted to ensure it's not a constant, latency-heavy operation. It stores these reflections in a dedicated memory collection with a lower retrieval weight, making the memory more refined over time.  
* **Lightweight Mood Engine (PAD-lite):** The plan introduces an internal mood state using PAD floats (Pleasure, Arousal, Dominance). This mood state is then used by the **Style Blender** to inform and shape AVA's tone. For example, a low Pleasure score might trigger a more empathetic tone.  
* **Persona Token Budget:** To maintain efficiency, the plan defines a budget for the tokens used to represent AVA's stance and persona in each turn.