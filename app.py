
import streamlit as st
import os
# Assuming the provided logic is in a file named 'main.py'
from main import MultiAgentDevFramework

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
        
        # Use st.secrets for API key in deployment, but allow direct input for local testing
        api_key = st.text_input(
            "OpenAI API Key", 
            type="password", 
            help="Required to access GPT models. You can also set it as an environment variable `OPENAI_API_KEY` or in `.streamlit/secrets.toml`."
        )
        
        # Check environment variable if API key is not provided in UI
        if not api_key:
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                st.success("API Key loaded from environment variable.")
            else:
                st.warning("Please provide an OpenAI API Key.")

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
            st.error("Please provide an OpenAI API Key in the sidebar or via environment variable.")
            return
        
        if not user_requirement:
            st.warning("Please enter a requirement.")
            return

        # Initialize System
        try:
            # Instantiate the framework from main.py
            framework = MultiAgentDevFramework(api_key=api_key, model_name=model_choice)
            
            # Container for progress
            with st.spinner("Agents are working... This may take a few minutes depending on the complexity."):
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
                st.markdown(results.get('requirements', 'No requirements generated.'))

            with tab2:
                st.subheader("Generated Python Code")
                st.code(results.get('code', '# No code generated.'), language='python')
                if 'code_review' in results:
                    with st.expander("View Review Status"):
                        st.write(results['code_review'])

            with tab3:
                st.subheader("Unit & Integration Tests")
                st.code(results.get('tests', '# No tests generated.'), language='python')

            with tab4:
                st.subheader("Project Documentation")
                st.markdown(results.get('docs', 'No documentation generated.'))

            with tab5:
                st.subheader("Deployment Configuration")
                st.markdown(results.get('deployment', 'No deployment configuration generated.'))

        except Exception as e:
            st.error(f"An error occurred during execution: {str(e)}")
            st.exception(e) # Display full traceback for debugging

if __name__ == "__main__":
    main()
