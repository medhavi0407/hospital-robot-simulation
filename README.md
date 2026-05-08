\# 🏥 AI-Driven Hospital Robot Task Management System



An intelligent multi-robot task allocation system for hospital logistics

using auction-based AI, NLP, BFS pathfinding, and real-time 3D simulation.



\## 🚀 Features

\- Auction-based task allocation algorithm (real-time, priority-weighted)

\- Rule-based NLP parser — no API or internet needed

\- BFS pathfinding on hospital grid (11 rooms, 5 corridors)

\- 2D browser dashboard (Flask + HTML5 Canvas)

\- Three.js 3D view with orbit controls

\- Babylon.js sci-fi 3D view (PBR, bloom, SSAO, neon effects)

\- CSV log export with full task and event history



\## 🛠️ How to Run



\### Requirements

\- Python 3.12

\- pip install flask pygame



\### Setup

```bash

py -3.12 -m venv venv

venv\\Scripts\\activate

pip install flask pygame

python app.py

```



\### Open in Browser

| URL | View |

|-----|------|

| http://localhost:5000 | 2D Dashboard |

| http://localhost:5000/3d | Three.js 3D View |

| http://localhost:5000/babylon | Babylon.js Sci-Fi 3D |



\## 🧠 Tech Stack

Python · Flask · Pygame · Three.js · Babylon.js · BFS · Auction Algorithm · NLP



\## 📁 Project Structure

    hospital_flask/
    ├── app.py               Flask routes and server
    ├── sim_engine.py        Background simulation thread
    ├── auction.py           Auction-based task allocation
    ├── nlp_parser.py        Rule-based NLP parser
    ├── pathfinding.py       BFS pathfinder
    ├── hospital_map.py      Hospital grid and room layout
    ├── task.py              Task dataclass and priorities
    ├── robot.py             Robot agent (Flask stub)
    └── templates/
        ├── index.html       2D browser dashboard
        ├── view3d.html      Three.js 3D view
        └── viewbjs.html     Babylon.js sci-fi 3D view

## 👨‍💻 Developed By Medhavi Saxena
B.Tech CSE — Jaypee Institute of Information Technology, Noida 
