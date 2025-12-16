This document provides comprehensive technical documentation for the `Multi-Agentic Coding Framework`, a Streamlit application that leverages AutoGen to simulate a software development lifecycle (SDLC) using multiple AI agents.

---

## Table of Contents
1.  [Overview](#1-overview)
2.  [Installation and Dependencies](#2-installation-and-dependencies)
3.  [Function and Class Definitions](#3-function-and-class-definitions)
    *   [`AgentConfig` Class](#agentconfig-class)
    *   [`MultiAgentDevFramework` Class](#multiagentdevframework-class)
    *   [`main()` Function](#main-function)
4.  [Usage Examples](#4-usage-examples)

---

## 1. Overview

The `Multi-Agentic Coding Framework` is a Streamlit-based web application designed to automate various stages of the software development lifecycle. It orchestrates a team of specialized AI agents, powered by Microsoft's AutoGen library and OpenAI's large language models, to collaboratively generate software artifacts from a natural language requirement.

The framework defines a sequential and iterative pipeline involving the following agent roles:
*   **Requirement Analyst**: Refines natural language input into structured Software Requirements Specifications (SRS).
*   **Senior Python Developer**: Writes robust, efficient, and clean Python code based on requirements and feedback.
*   **Code Reviewer**: Reviews code for correctness, efficiency, security, and style, providing feedback for iterative improvement.
*   **QA Automation Engineer**: Generates comprehensive Python test suites (e.g., using `unittest` or `pytest`).
*   **Technical Writer**: Creates detailed Markdown documentation for the generated code.
*   **DevOps Engineer**: Generates deployment configurations, such as `requirements.txt` and `Dockerfile` or `run.sh` scripts.

The application provides a user-friendly interface to input requirements, configure the LLM (API key, model), and view the generated outputs across different SDLC stages in a tabbed layout.

## 2. Installation and Dependencies

To run the `Multi-Agentic Coding Framework`, you need Python 3.8+ and the following libraries:

*   `streamlit`: For building the web application UI.
*   `autogen`: The multi-agent conversation framework.
*   `os`: Python's standard library for interacting with the operating system (no explicit installation needed).

### Prerequisites

1.  **Python**: Ensure you have Python 3.8 or newer installed.
    ```bash
    python --version
    ```
2.  **OpenAI API Key**: An OpenAI API key is required to access the GPT models used by the agents. You can obtain one from the [OpenAI platform](https://platform.openai.com/account/api-keys).

### Installation Steps

1.  **Create a Virtual Environment (Recommended)**:
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

2.  **Install Dependencies**:
    ```bash
    pip install streamlit autogen
    ```

3.  **Save the Code**:
    Save the provided Python code into a file named `app.py` (or any other `.py` file).

## 3. Function and Class Definitions

This section details the core components of the `Multi-Agentic Coding Framework`.

### `AgentConfig` Class

A utility class for generating LLM configuration dictionaries required by AutoGen agents.

#### `get_llm_config(api_key: str, model: str) -> Dict[str, Any]`

*   **Description**: A static method that constructs the `llm_config` dictionary for AutoGen agents. This dictionary specifies the LLM model to use, the API key, and other parameters like temperature and timeout.
*   **Parameters**:
    *   `api_key` (`str`): The OpenAI API key used for authentication.
    *   `model` (`str`): The specific OpenAI model name (e.g., `'gpt-4o'`, `'gpt-3.5-turbo'`).
*   **Returns**:
    *   `Dict[str, Any]`: A dictionary containing the LLM configuration.
*   **Configuration Details**:
    *   `config_list`: A list of dictionaries, each specifying a model and its API key.
    *   `temperature`: Set to `0.2` for more deterministic and consistent code generation.
    *   `timeout`: Set to `120` seconds for API requests.

### `MultiAgentDevFramework` Class

This class encapsulates the entire multi-agentic coding workflow, from agent initialization to orchestrating the development pipeline.

#### `__init__(self, api_key: str, model_name: str)`

*   **Description**: Initializes the `MultiAgentDevFramework` instance. It sets up the LLM configuration and then initializes all the individual AI agents.
*   **Parameters**:
    *   `api_key` (`str`): The OpenAI API key.
    *   `model_name` (`str`): The name of the LLM model to be used by the agents.

#### `_init_agents(self)`

*   **Description**: A private method responsible for initializing all the AutoGen agents used in the framework. Each agent is configured with a specific `name`, `llm_config`, and a detailed `system_message` that defines its role and responsibilities.
*   **Agents Initialized**:
    *   `User_Proxy` (`autogen.UserProxyAgent`): Acts as the orchestrator and manager, facilitating communication between agents.
        *   `human_input_mode="NEVER"`: Ensures fully autonomous operation without requiring human input during conversations.
        *   `code_execution_config=False`: Disables local code execution for security reasons.
    *   `Requirement_Analyst` (`autogen.AssistantAgent`): Focuses on refining user input into structured SRS.
    *   `Senior_Python_Developer` (`autogen.AssistantAgent`): Responsible for writing and fixing Python code.
    *   `Code_Reviewer` (`autogen.AssistantAgent`): Reviews code for quality, efficiency, security, and style. Outputs "APPROVED" if satisfactory, otherwise provides feedback.
    *   `QA_Engineer` (`autogen.AssistantAgent`): Generates Python test cases.
    *   `Technical_Writer` (`autogen.AssistantAgent`): Creates Markdown documentation.
    *   `DevOps_Engineer` (`autogen.AssistantAgent`): Generates deployment configurations (`requirements.txt`, `Dockerfile`/`run.sh`).

#### `run_workflow(self, user_input: str) -> Dict[str, str]`

*   **Description**: Executes the complete multi-agent software development workflow based on the provided user requirement. It orchestrates sequential and iterative interactions between the agents.
*   **Parameters**:
    *   `user_input` (`str`): The natural language software requirement provided by the user.
*   **Returns**:
    *   `Dict[str, str]`: A dictionary containing the generated artifacts from each stage of the workflow. Keys include `'requirements'`, `'code'`, `'code_review'`, `'tests'`, `'docs'`, and `'deployment'`.
*   **Workflow Stages**:
    1.  **Requirement Analysis**: The `User_Proxy` initiates a chat with the `Requirement_Analyst` to refine the `user_input` into structured requirements.
    2.  **Code Generation & Review (Iterative)**:
        *   The `User_Proxy` requests initial code from the `Senior_Python_Developer` based on the refined requirements.
        *   An iterative loop (up to `max_retries=3`) is then entered:
            *   The `Code_Reviewer` reviews the `current_code`.
            *   If the reviewer outputs "APPROVED", the loop terminates.
            *   Otherwise, the `Senior_Python_Developer` receives the feedback and the `current_code` to produce a corrected version.
        *   If `max_retries` are exhausted without approval, the current version of the code is used.
    3.  **Test Case Generation**: The `QA_Engineer` generates a test suite for the final approved (or last iterated) code.
    4.  **Documentation Generation**: The `Technical_Writer` generates comprehensive Markdown documentation for the code.
    5.  **Deployment Configuration**: The `DevOps_Engineer` generates deployment scripts, including `requirements.txt` and a `Dockerfile` or `run.sh` script.
*   **Streamlit Integration**: Uses `st.info`, `st.warning`, `st.error` to display real-time progress and status messages in the Streamlit UI.

### `main()` Function

The entry point for the Streamlit application, responsible for setting up the UI, handling user input, and triggering the multi-agent workflow.

*   **Description**: Configures the Streamlit page, displays the application title and description, creates input fields for API key and user requirements, and presents the results in a tabbed interface.
*   **UI Components**:
    *   **Sidebar**:
        *   "OpenAI API Key" input field (masked as password).
        *   "Model" selection dropdown (`gpt-4o`, `gpt-4-turbo`, `gpt-3.5-turbo`).
        *   Lists active agents with success indicators.
    *   **Main Area**:
        *   "Enter Software Requirements" text area for user input.
        *   "🚀 Start Development Cycle" button to initiate the workflow.
*   **Workflow Trigger**:
    *   Upon clicking the "Start Development Cycle" button:
        *   It validates the presence of an API key and user requirement.
        *   Initializes `MultiAgentDevFramework` with the provided API key and selected model.
        *   Calls `framework.run_workflow()` within a `st.spinner` to show progress.
        *   Displays the `results` in five distinct tabs: "Requirements", "Final Code", "Test Cases", "Documentation", and "Deployment".
*   **Error Handling**: Includes a `try-except` block to catch and display any exceptions that occur during the workflow execution.

## 4. Usage Examples

Follow these steps to run the `Multi-Agentic Coding Framework` and generate software artifacts.

1.  **Save the Code**:
    Save the entire provided Python code into a file named `app.py`.

2.  **Run the Streamlit Application**:
    Open your terminal or command prompt, navigate to the directory where you saved `app.py`, and run:
    ```bash
    streamlit run app.py
    ```

3.  **Access the Application**:
    Your web browser should automatically open to `http://localhost:8501` (or a similar address). If not, open your browser and navigate to that URL.

4.  **Configure the Application**:
    *   **Sidebar**:
        *   Enter your **OpenAI API Key** in the "OpenAI API Key" text field.
        *   Select your preferred **Model** (e.g., `gpt-4o`) from the dropdown.
    *   **Main Area**:
        *   In the "Enter Software Requirements (Natural Language):" text area, type your software idea.

    **Example Requirement**:
    ```
    Create a Python script that scrapes the current weather for a given city using a public API (e.g., OpenWeatherMap, though you don't need to implement the API key part, just structure the code for it). The script should take the city name as a command-line argument and print the temperature and a brief description of the weather. Include error handling for invalid city names.
    ```

5.  **Start the Development Cycle**:
    Click the "🚀 Start Development Cycle" button.

6.  **Observe Progress**:
    The application will display "Agents are working... This may take a minute." along with status messages (`🤖 Analyst is refining requirements...`, `🤖 Developer is writing initial code...`, etc.) as the agents progress through the workflow.

7.  **View Results**:
    Once the workflow completes, the results will be displayed in separate tabs:
    *   **📋 Requirements**: The structured requirements refined by the Analyst.
    *   **💻 Final Code**: The Python code generated and reviewed by the Developer and Reviewer.
    *   **🧪 Test Cases**: Python unit tests generated by the QA Engineer.
    *   **📄 Documentation**: Markdown documentation for the project and code.
    *   **🚀 Deployment**: `requirements.txt` and deployment scripts (e.g., `Dockerfile`).

    You can switch between these tabs to inspect the outputs from each stage of the automated SDLC.

This comprehensive documentation should enable users and developers to understand, install, and effectively use the `Multi-Agentic Coding Framework`.