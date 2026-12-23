# Diagrams

Each diagram has an editable `.drawio` file plus an SVG and a PNG. Component names are the same in every view.
Orange is new, purple is a Phase 2 agent, white already exists.

## The three main views
| Diagram | Shows |
|---|---|
| [c1-context](c1-context.png) | Who uses Sanad, which systems it depends on, and the Saudi data border |
| [c2-deployment](c2-deployment.png) | Every service, how many copies run, and where: the Saudi border, the Google Cloud region in Dammam and its zones. Serving (OLTP) and analytics (OLAP) are kept apart |
| [c3-assistant-dual-path](c3-assistant-dual-path.png) | Policy ingestion and customer answers |

## Sequence diagrams
| Diagram | Shows |
|---|---|
| [seq-1-return-question](seq-1-return-question.png) | A two-turn return question |
| [seq-2-campaign-agent](seq-2-campaign-agent.png) | Building and approving a campaign over several turns |
| [seq-3-refund-request](seq-3-refund-request.png) | A refund request, approved or declined |
| [seq-4-model-failover](seq-4-model-failover.png) | What customers see when Groq fails |
| [seq-5-home-page](seq-5-home-page.png) | A personal home page |
| [seq-6-policy-change](seq-6-policy-change.png) | A policy changes, and two customers get different answers |

## More views
| Diagram | Shows |
|---|---|
| [c2-proof-of-concept](c2-proof-of-concept.png) | What runs on one laptop, its networks, and what differs from the design |
| [c2-autoscaling](c2-autoscaling.png) | What makes each part grow, and what happens when it cannot |
| [c3-personalization](c3-personalization.png) | Nightly training and the home page |
| [c3-campaign-agent](c3-campaign-agent.png) | The category managers' agent, its tools and approvals |
| [c3-release-gate](c3-release-gate.png) | How a version of the agents is tested, kept, released or blocked |
| [c3-refund-request](c3-refund-request.png) | How a refund request reaches a person |
