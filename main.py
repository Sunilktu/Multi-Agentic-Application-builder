import streamlit as st
import autogen
from typing import Dict, List, Optional, Union, Any
import os

# ==============================================================================
# CONFIGURATION & SETUP
# ==============================================================================

class AgentConfig:
    """Configuration handler for AutoGen agents."""
    
    @staticmethod
    def get_llm_config(api_key: str, model: str) -> Dict[str, Any]:
        """
        Generates the LLM configuration dictionary.
        
        Args:
            api_key (str): The OpenAI API key.
            model (str): The specific model to use (e.g., 'gpt-4o', 'gpt-3.5-turbo').
            
        Returns:
            Dict[str, Any]: Configuration dictionary for AutoGen agents.
        """
        return {
            "config_list": [
                {
                    "model": model,
                    "api_key": api_key
                }
            ],
            "temperature": 0.2,  # Low temperature for deterministic code generation
            "timeout": 120,
        }

# ==============================================================================
# CORE LOGIC: MULTI-AGENT SYSTEM
# ==============================================================================

class MultiAgentDevFramework:
    """
    Encapsulates the Multi-Agentic Coding Framework logic.
    Orchestrates the workflow between Requirement, Coding, Review, Test, Doc, and Deploy agents.
    """

    def __init__(self, api_key: str, model_name: str):
        """
        Initialize the framework with API credentials and model selection.
        
        Args:
            api_key (str): OpenAI API Key.
            model_name (str): The LLM model name selected by the user.
        """
        self.llm_config = AgentConfig.get_llm_config(api_key, model_name)
        self._init_agents()

    def _init_agents(self):
        """Initialize all agents with specific system prompts based on SRS."""
        
        # FR1.8: Collaborative Agent Interaction (UserProxy acts as the bridge/manager)
        self.user_proxy = autogen.UserProxyAgent(
            name="User_Proxy",
            human_input_mode="NEVER",
            max_consecutive_auto_reply=0,
            code_execution_config=False,  # Security: Prevent local execution of untrusted code
        )

        # FR1.1: Requirement Analysis Agent
        self.req_analyst = autogen.AssistantAgent(
            name="Requirement_Analyst",
            llm_config=self.llm_config,
            system_message="""You are a Senior Technical Business Analyst. 
            Your goal is to take natural language input and refine it into structured Software Requirements Specifications (SRS).
            Break down the request into functional requirements, non-functional requirements, and technical constraints.
            Output clear, bulleted text."""
        )

        # FR1.2: Coding Agent
        self.coder = autogen.AssistantAgent(
            name="Senior_Python_Developer",
            llm_config=self.llm_config,
            system_message="""You are a Senior Python Engineer.
            Your goal is to write robust, efficient, and clean Python code based on provided requirements or feedback.
            - Use modern Python practices (type hinting, docstrings).
            - Return the complete code in a single block if possible, or clearly separated files.
            - Do not use markdown backticks (```) in your final output if it interferes with parsing, but standard markdown is acceptable for display.
            - If you are fixing code based on feedback, output the FULL corrected code, not just diffs."""
        )

        # FR1.3: Code Review Agent
        self.reviewer = autogen.AssistantAgent(
            name="Code_Reviewer",
            llm_config=self.llm_config,
            system_message="""You are a Lead Software Architect and Security Expert.
            Review the provided code for:
            1. Correctness (Does it meet requirements?)
            2. Efficiency (Time/Space complexity)
            3. Security (Vulnerabilities, input validation)
            4. Style (PEP8, modularity)
            
            If the code is acceptable, output EXACTLY: 'APPROVED'.
            If issues exist, list them clearly and ask the developer to fix them."""
        )

        # FR1.5: Test Case Generation Agent
        self.tester = autogen.AssistantAgent(
            name="QA_Engineer",
            llm_config=self.llm_config,
            system_message="""You are a QA Automation Engineer.
            Generate a comprehensive Python test suite (using `unittest` or `pytest`) for the provided code.
            Ensure at least one functional test case per module.
            Include edge cases and integration tests where applicable."""
        )

        # FR1.4: Documentation Agent
        self.documenter = autogen.AssistantAgent(
            name="Technical_Writer",
            llm_config=self.llm_config,
            system_message="""You are a Technical Writer.
            Generate comprehensive Markdown documentation for the provided code.
            Include:
            - Project Overview
            - Installation Instructions
            - Usage Examples
            - API Reference (Function/Class explanations)"""
        )

        # FR1.6: Deployment Configuration Agent
        self.deployer = autogen.AssistantAgent(
            name="DevOps_Engineer",
            llm_config=self.llm_config,
            system_message="""You are a DevOps Engineer.
            Generate deployment scripts for the project.
            1. A `requirements.txt` file.
            2. A `Dockerfile` or a shell script (`run.sh`) to set up the environment and run the application.
            Ensure instructions are clear."""
        )

    def run_workflow(self, user_input: str) -> Dict[str, str]:
        """
        Executes the sequential and iterative pipeline defined in SRS Section 5.
        Returns a dictionary containing artifacts from each stage.
        """
        artifacts = {}
        
        # 1. Requirement Analysis
        # ---------------------------------------------------------
        st.info("🤖 Analyst is refining requirements...")
        chat_res_req = self.user_proxy.initiate_chat(
            self.req_analyst,
            message=f"Analyze this request and provide structured requirements: {user_input}",
            summary_method="last_msg"
        )
        artifacts['requirements'] = chat_res_req.summary
        
        # 2. Code Generation & 3. Code Review (Iterative Loop)
        # ---------------------------------------------------------
        # FR1.9 & FR1.10: Iterative Refinement
        
        max_retries = 3
        retry_count = 0
        approved = False
        
        # Initial Code Generation
        st.info("🤖 Developer is writing initial code...")
        chat_res_code = self.user_proxy.initiate_chat(
            self.coder,
            message=f"Generate Python code based on these requirements:\n\n{artifacts['requirements']}",
            summary_method="last_msg"
        )
        current_code = chat_res_code.summary
        
        while not approved and retry_count < max_retries:
            st.info(f"🤖 Reviewer is analyzing code (Iteration {retry_count + 1})...")
            
            # Review
            chat_res_review = self.user_proxy.initiate_chat(
                self.reviewer,
                message=f"Review this code:\n\n{current_code}",
                summary_method="last_msg"
            )
            review_feedback = chat_res_review.summary
            
            if "APPROVED" in review_feedback:
                approved = True
                artifacts['code_review'] = "Code Approved."
            else:
                retry_count += 1
                st.warning(f"⚠️ Issues found. Sending back to developer...")
                
                # Fix Code
                # FIX: Explicitly including current_code in the prompt to prevent context loss
                fix_prompt = (
                    f"The code needs improvement based on the following feedback:\n\n{review_feedback}\n\n"
                    f"Here is the current code that needs fixing:\n\n{current_code}\n\n"
                    f"Please return the FULL corrected code."
                )
                
                chat_res_fix = self.user_proxy.initiate_chat(
                    self.coder,
                    message=fix_prompt,
                    summary_method="last_msg"
                )
                current_code = chat_res_fix.summary
        
        if not approved:
            st.error("❌ Max retries reached. Proceeding with current version of code.")
        
        artifacts['code'] = current_code

        # 4. Test Case Generation
        # ---------------------------------------------------------
        st.info("🤖 QA Engineer is writing tests...")
        chat_res_test = self.user_proxy.initiate_chat(
            self.tester,
            message=f"Generate tests for this code:\n\n{artifacts['code']}",
            summary_method="last_msg"
        )
        artifacts['tests'] = chat_res_test.summary

        # 5. Documentation Generation
        # ---------------------------------------------------------
        st.info("🤖 Technical Writer is generating docs...")
        chat_res_doc = self.user_proxy.initiate_chat(
            self.documenter,
            message=f"Write documentation for this code:\n\n{artifacts['code']}",
            summary_method="last_msg"
        )
        artifacts['docs'] = chat_res_doc.summary

        # 6. Deployment Configuration
        # ---------------------------------------------------------
        st.info("🤖 DevOps Engineer is creating deployment scripts...")
        chat_res_deploy = self.user_proxy.initiate_chat(
            self.deployer,
            message=f"Create deployment config (requirements.txt, Dockerfile) for this code:\n\n{artifacts['code']}",
            summary_method="last_msg"
        )
        artifacts['deployment'] = chat_res_deploy.summary

        return artifacts

# ==============================================================================
# UI LAYER: STREAMLIT
# ==============================================================================

def main():
    st.set_page_config(page_title="Multi-Agent Coding Framework", layout="wide", page_icon="🤖")
    
    st.title("🤖 Multi-Agentic Coding Framework")
    st.markdown("""
    **Automated Software Development Lifecycle (SDLC)** powered by AutoGen.
    Enter your idea, and the agents will Collaborate, Code, Review, Test, Document, and Deploy.
    """)

    # Sidebar for Configuration
    with st.sidebar:
        st.header("Configuration")
        api_key = st.text_input("OpenAI API Key", type="password", help="Required to access GPT-4 models.")
        # FIX: Model choice is now captured to be passed to the framework
        model_choice = st.selectbox("Model", ["gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"], index=0)
        st.markdown("---")
        st.markdown("### Agents Active")
        st.success("✅ Req Analyst")
        st.success("✅ Coder")
        st.success("✅ Reviewer")
        st.success("✅ QA Engineer")
        st.success("✅ Tech Writer")
        st.success("✅ DevOps")

    # Main Input Area
    user_requirement = st.text_area("Enter Software Requirements (Natural Language):", height=150, 
                                    placeholder="E.g., Create a Python script that scrapes stock prices for Apple and Microsoft every 5 minutes and saves them to a CSV file.")

    if st.button("🚀 Start Development Cycle"):
        if not api_key:
            st.error("Please provide an OpenAI API Key in the sidebar.")
            return
        
        if not user_requirement:
            st.warning("Please enter a requirement.")
            return

        # Initialize System
        try:
            # FIX: Passing the selected model_choice to the framework
            framework = MultiAgentDevFramework(api_key=api_key, model_name=model_choice)
            
            # Container for progress
            with st.spinner("Agents are working... This may take a minute."):
                results = framework.run_workflow(user_requirement)
            
            st.success("Workflow Completed Successfully!")

            # Display Results in Tabs
            tab1, tab2, tab3, tab4, tab5 = st.tabs([
                "📋 Requirements", 
                "💻 Final Code", 
                "🧪 Test Cases", 
                "📄 Documentation", 
                "🚀 Deployment"
            ])

            with tab1:
                st.subheader("Refined Requirements")
                st.markdown(results.get('requirements', 'No output'))

            with tab2:
                st.subheader("Generated Python Code")
                st.code(results.get('code', '# No code generated'), language='python')
                if 'code_review' in results:
                    with st.expander("View Review Status"):
                        st.write(results['code_review'])

            with tab3:
                st.subheader("Unit & Integration Tests")
                st.code(results.get('tests', '# No tests generated'), language='python')

            with tab4:
                st.subheader("Project Documentation")
                st.markdown(results.get('docs', 'No documentation'))

            with tab5:
                st.subheader("Deployment Configuration")
                st.markdown(results.get('deployment', 'No deployment scripts'))

        except Exception as e:
            st.error(f"An error occurred during execution: {str(e)}")
            # For debugging purposes in development
            # st.exception(e)

if __name__ == "__main__":
    main()