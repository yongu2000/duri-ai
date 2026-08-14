from langgraph.graph import END, START, StateGraph

from app.agent.recommendation.nodes import RecommendationNodes
from app.agent.state import DuriAgentState


def build_recommendation_graph(nodes: RecommendationNodes):
    graph = StateGraph(DuriAgentState)
    graph.add_node("analyze_request_node", nodes.analyze_request_node)
    graph.add_node("place_search_node", nodes.place_search_node)
    graph.add_node("rank_candidates_node", nodes.rank_candidates_node)
    graph.add_node("itinerary_generator_node", nodes.itinerary_generator_node)
    graph.add_node("response_node", nodes.response_node)

    graph.add_edge(START, "analyze_request_node")
    graph.add_edge("analyze_request_node", "place_search_node")
    graph.add_edge("place_search_node", "rank_candidates_node")
    graph.add_edge("rank_candidates_node", "itinerary_generator_node")
    graph.add_edge("itinerary_generator_node", "response_node")
    graph.add_edge("response_node", END)
    return graph.compile()
