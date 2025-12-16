
import pytest
from unittest.mock import MagicMock, patch, call
import sys
import os

# Assuming the provided code is saved in a file named 'app.py'.
# If the code is in the same file, we can import directly. 
# For this test suite, we will mock the imports to ensure isolation 
# and allow this script to run regardless of the filename of the source.

# Mocking external dependencies before importing the app
sys.modules["streamlit"] = MagicMock()
sys.modules["autogen"] = MagicMock()

# Import the application code (assuming it's in the current namespace or importable)
# In a real scenario, you would do: from app import AgentConfig, MultiAgentDevFramework, main
# Here, we assume the classes are available. If running this as a standalone file 
# alongside the source, we need to ensure the source classes are defined.
# For the purpose of this output, I will assume the user's code is in 'app.py'.

try:
    import app
except ImportError:
    # If app.py doesn't exist (e.g. running in a CI environment without the file),
    # we create dummy classes to allow the tests to be syntactically correct 
    # for the sake of the example, though they would fail at runtime without the real code.
    # Ideally, save the user's code as app.py before running this.
    pass

# ==============================================================================
# TEST SUITE
# ==============================================================================

@pytest.fixture
def mock_streamlit():
    with patch("app.st") as mock_st:
        yield mock_st

@pytest.fixture
def mock_autogen():
    with patch("app.autogen") as mock_ag:
        yield mock_ag

class TestAgentConfig:
    """Unit tests for AgentConfig class."""

    def test_get_llm_config(self):
        """Test that LLM config is generated correctly."""
        api_key = "test-key"
        model = "gpt-4o"
        
        config = app.AgentConfig.get_llm_config(api_key, model)
        
        assert config["temperature"] == 0.2
        assert config["timeout"] == 120
        assert config["config_list"][0]["model"] == model
        assert config["config_list"][0]["api_key"] == api_key

class TestMultiAgentDevFramework:
    """Unit tests for MultiAgentDevFramework class."""

    def setup_method(self):
        self.api_key = "sk-test"
        self.model = "gpt-4o"

    @patch("app.autogen.UserProxyAgent")
    @patch("app.autogen.AssistantAgent")
    def test_init_agents(self, mock_assistant, mock_user_proxy):
        """Test that all agents are initialized correctly."""
        framework = app.MultiAgentDevFramework(self.api_key, self.model)
        
        # Check UserProxy initialization
        mock_user_proxy.assert_called_once()
        args, kwargs = mock_user_proxy.call_args
        assert kwargs["name"] == "User_Proxy"
        assert kwargs["human_input_mode"] == "NEVER"

        # Check Assistant Agents initialization
        # We expect 6 assistants: Req, Coder, Reviewer, Tester, Doc, Deployer
        assert mock_assistant.call_count == 6
        
        # Verify specific agents were created by checking names in calls
        agent_names = [call.kwargs['name'] for call in mock_assistant.call_args_list]
        expected_agents = [
            "Requirement_Analyst", "Senior_Python_Developer", "Code_Reviewer",
            "QA_Engineer", "Technical_Writer", "DevOps_Engineer"
        ]
        for agent in expected_agents:
            assert agent in agent_names

    @patch("app.autogen.UserProxyAgent")
    @patch("app.autogen.AssistantAgent")
    def test_run_workflow_happy_path(self, mock_assistant, mock_user_proxy):
        """
        Test the workflow where code is approved immediately (0 retries).
        """
        # Setup Framework
        framework = app.MultiAgentDevFramework(self.api_key, self.model)
        
        # Mock the chat results
        # Sequence: Req -> Code -> Review (Approved) -> Test -> Doc -> Deploy
        mock_chat_res = MagicMock()
        mock_chat_res.summary = "Mock Output"
        
        # Specific summaries for logic checks
        req_res = MagicMock(summary="Requirements Doc")
        code_res = MagicMock(summary="print('hello')")
        review_res = MagicMock(summary="APPROVED") # Triggers exit of loop
        test_res = MagicMock(summary="def test_x(): pass")
        doc_res = MagicMock(summary="README.md")
        deploy_res = MagicMock(summary="Dockerfile")

        # Configure the side_effect of initiate_chat
        framework.user_proxy.initiate_chat.side_effect = [
            req_res,    # 1. Req Analysis
            code_res,   # 2. Initial Code
            review_res, # 3. Review (Approved)
            test_res,   # 4. Tests
            doc_res,    # 5. Docs
            deploy_res  # 6. Deploy
        ]

        # Run
        artifacts = framework.run_workflow("Build a bot")

        # Assertions
        assert artifacts['requirements'] == "Requirements Doc"
        assert artifacts['code'] == "print('hello')"
        assert artifacts['code_review'] == "Code Approved."
        assert artifacts['tests'] == "def test_x(): pass"
        assert framework.user_proxy.initiate_chat.call_count == 6

    @patch("app.autogen.UserProxyAgent")
    @patch("app.autogen.AssistantAgent")
    def test_run_workflow_retry_logic(self, mock_assistant, mock_user_proxy):
        """
        Test the workflow where code is rejected once, fixed, then approved.
        """
        framework = app.MultiAgentDevFramework(self.api_key, self.model)

        # Sequence: 
        # 1. Req 
        # 2. Code (Initial)
        # 3. Review (Rejected)
        # 4. Code (Fix)
        # 5. Review (Approved)
        # 6. Test 
        # 7. Doc 
        # 8. Deploy

        req_res = MagicMock(summary="Reqs")
        code_initial = MagicMock(summary="Bad Code")
        review_reject = MagicMock(summary="Fix indentation")
        code_fix = MagicMock(summary="Good Code")
        review_approve = MagicMock(summary="APPROVED")
        test_res = MagicMock(summary="Tests")
        doc_res = MagicMock(summary="Docs")
        deploy_res = MagicMock(summary="Deploy")

        framework.user_proxy.initiate_chat.side_effect = [
            req_res,
            code_initial,
            review_reject, # Loop 1
            code_fix,      # Fix 1
            review_approve,# Loop 2 (Exit)
            test_res,
            doc_res,
            deploy_res
        ]

        artifacts = framework.run_workflow("Build a bot")

        assert artifacts['code'] == "Good Code"
        assert artifacts['code_review'] == "Code Approved."
        # Check that initiate_chat was called 8 times
        assert framework.user_proxy.initiate_chat.call_count == 8

    @patch("app.autogen.UserProxyAgent")
    @patch("app.autogen.AssistantAgent")
    def test_run_workflow_max_retries_exceeded(self, mock_assistant, mock_user_proxy):
        """
        Test the workflow where code is never approved and max retries (3) are reached.
        """
        framework = app.MultiAgentDevFramework(self.api_key, self.model)

        # Sequence:
        # 1. Req
        # 2. Code (Initial)
        # 3. Review (Reject 1) -> 4. Fix 1
        # 5. Review (Reject 2) -> 6. Fix 2
        # 7. Review (Reject 3) -> 8. Fix 3
        # 9. Review (Reject 4 - Max retries hit, loop breaks)
        # 10. Test ...

        # Note: The code logic is: while not approved and retry_count < max_retries.
        # Max retries is 3.
        # Iteration 0: Review -> Reject -> Fix -> retry_count=1
        # Iteration 1: Review -> Reject -> Fix -> retry_count=2
        # Iteration 2: Review -> Reject -> Fix -> retry_count=3
        # Loop condition `retry_count < 3` fails.

        req_res = MagicMock(summary="Reqs")
        code_res = MagicMock(summary="Code")
        review_reject = MagicMock(summary="Issues")
        
        # Construct side effect
        side_effects = [req_res, code_res] # Initial
        
        # 3 Retries (Review + Fix)
        for _ in range(3):
            side_effects.append(review_reject)
            side_effects.append(code_res)
            
        # After loop breaks, it proceeds to Test, Doc, Deploy
        side_effects.extend([MagicMock(summary="T"), MagicMock(summary="D"), MagicMock(summary="Dep")])

        framework.user_proxy.initiate_chat.side_effect = side_effects

        artifacts = framework.run_workflow("Build a bot")

        # Should not have 'code_review' key as "Code Approved."
        assert 'code_review' not in artifacts
        # Should still produce artifacts based on last version of code
        assert artifacts['code'] == "Code"
        # Verify st.error was called indicating max retries
        app.st.error.assert_called_with("❌ Max retries reached. Proceeding with current version of code.")

class TestMain:
    """Unit tests for the Streamlit UI (main function)."""

    @patch("app.MultiAgentDevFramework")
    def test_main_no_api_key(self, mock_framework, mock_streamlit):
        """Test UI behavior when API key is missing."""
        # Setup sidebar inputs
        # text_input (API Key) -> ""
        # selectbox (Model) -> "gpt-4o"
        mock_streamlit.sidebar.text_input.return_value = ""
        mock_streamlit.sidebar.selectbox.return_value = "gpt-4o"
        
        # Setup main input
        mock_streamlit.text_area.return_value = "Do something"
        
        # Setup Button Click
        mock_streamlit.button.return_value = True

        app.main()

        # Assert Error shown
        mock_streamlit.error.assert_called_with("Please provide an OpenAI API Key in the sidebar.")
        # Assert Framework NOT initialized
        mock_framework.assert_not_called()

    @patch("app.MultiAgentDevFramework")
    def test_main_no_requirement(self, mock_framework, mock_streamlit):
        """Test UI behavior when requirement text is missing."""
        mock_streamlit.sidebar.text_input.return_value = "sk-123"
        mock_streamlit.sidebar.selectbox.return_value = "gpt-4o"
        mock_streamlit.text_area.return_value = "" # Empty requirement
        mock_streamlit.button.return_value = True

        app.main()

        mock_streamlit.warning.assert_called_with("Please enter a requirement.")
        mock_framework.assert_not_called()

    @patch("app.MultiAgentDevFramework")
    def test_main_success_flow(self, mock_framework_cls, mock_streamlit):
        """Test successful execution of the main UI flow."""
        # Inputs
        mock_streamlit.sidebar.text_input.return_value = "sk-123"
        mock_streamlit.sidebar.selectbox.return_value = "gpt-4o"
        mock_streamlit.text_area.return_value = "Build an app"
        mock_streamlit.button.return_value = True

        # Mock Framework Instance and run_workflow return
        mock_instance = mock_framework_cls.return_value
        mock_instance.run_workflow.return_value = {
            'requirements': 'Reqs',
            'code': 'print("hi")',
            'code_review': 'Code Approved.',
            'tests': 'Tests',
            'docs': 'Docs',
            'deployment': 'Deploy'
        }

        # Mock Tabs (Streamlit tabs return a list of context managers)
        mock_tabs = [MagicMock(), MagicMock(), MagicMock(), MagicMock(), MagicMock()]
        mock_streamlit.tabs.return_value = mock_tabs

        app.main()

        # Assert Framework initialized with correct args
        mock_framework_cls.assert_called_with(api_key="sk-123", model_name="gpt-4o")
        
        # Assert workflow run
        mock_instance.run_workflow.assert_called_with("Build an app")
        
        # Assert Success message
        mock_streamlit.success.assert_any_call("Workflow Completed Successfully!")
        
        # Assert Code was displayed
        mock_streamlit.code.assert_any_call('print("hi")', language='python')

    @patch("app.MultiAgentDevFramework")
    def test_main_exception_handling(self, mock_framework_cls, mock_streamlit):
        """Test that exceptions during workflow are caught and displayed."""
        mock_streamlit.sidebar.text_input.return_value = "sk-123"
        mock_streamlit.button.return_value = True
        mock_streamlit.text_area.return_value = "Do work"

        # Make run_workflow raise an exception
        mock_instance = mock_framework_cls.return_value
        mock_instance.run_workflow.side_effect = Exception("API Error")

        app.main()

        mock_streamlit.error.assert_called_with("An error occurred during execution: API Error")

if __name__ == "__main__":
    pytest.main()
