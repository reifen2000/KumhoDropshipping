from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from langchain_openai import ChatOpenAI
import os
from django.conf import settings

def get_bi_agent():
    """
    Initializes and returns a LangChain SQL Agent for BI queries.
    """
    # Construct Database URI from Django Settings
    # This assumes PostgreSQL or SQLite.
    db_config = settings.DATABASES['default']
    
    if db_config['ENGINE'] == 'django.db.backends.postgresql':
        db_uri = f"postgresql://{db_config['USER']}:{db_config['PASSWORD']}@{db_config['HOST']}:{db_config.get('PORT', 5432)}/{db_config['NAME']}"
    else:
        # Fallback to SQLite
        db_path = db_config['NAME']
        db_uri = f"sqlite:///{db_path}"

    db = SQLDatabase.from_uri(db_uri)
    
    # Initialize LLM
    llm = ChatOpenAI(
        model="gpt-4o",
        temperature=0,
        api_key=os.environ.get("OPENAI_API_KEY")
    )

    # Create Agent
    agent_executor = create_sql_agent(
        llm=llm,
        db=db,
        agent_type="openai-tools",
        verbose=True,
        prefix="""You are a Senior BI Analyst for a tire company. 
        You have access to tables: inventory_product, inventory_order, inventory_shipment.
        
        Rules:
        1. Always return the final answer in a clean format.
        2. If asked about "sales", refer to the 'inventory_order' table.
        3. If asked about "stock", refer to 'inventory_product'.
        """
    )
    
    return agent_executor

def run_query(query: str):
    """
    Helper function to run a query against the agent.
    """
    agent = get_bi_agent()
    try:
        result = agent.invoke({"input": query})
        return result['output']
    except Exception as e:
        return f"Error running BI query: {str(e)}"
