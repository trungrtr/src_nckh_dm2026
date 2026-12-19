## 4.6 Recommendation Module: A Three-Tier Architecture

To address the limitations of standard heuristic-based course recommendations, we formulate the roadmap generation as a three-tier pipeline: Utility Ranking, Eligibility Filtering, and Multi-Semester Planning.

### 4.6.1 Tier 1: Gap-Aware Submodular Utility (Ranking)

Standard recommendation approaches evaluate the relevance between a course $c$ and an occupation $t$ using direct embedding similarity (e.g., Cosine Similarity). However, this ignores the underlying skill structure (the bipartite relationships between courses and skills, and skills and occupations). We propose a gap-aware utility function that explicitly models skill coverage.

Let $p(c,k) \in [0,1]$ be the probability that course $c$ provides skill $k$. This probability is derived from our Knowledge Graph (both ground-truth edges and CompGCN predicted edges). Let $d(t,k)$ be the demand weight of skill $k$ for occupation $t$ (extracted from ESCO, smoothed by Inverse Document Frequency to penalize overly generic skills).

The skill coverage state of a student who has completed a set of courses $C$ is modeled as a noisy-OR function:
$$s(C, k) = 1 - \prod_{c \in C} (1 - p(c,k))$$

The overall utility function (Coverage) for a set of courses $S$ given a target occupation $t$ is:
$$f(S) = \sum_{k} d(t,k) \left[ 1 - \prod_{c \in S} (1 - p(c,k)) \right]$$

Since $f(S)$ is a monotone submodular function, we can greedily select the next best course by maximizing its marginal utility:
$$\Delta(c \mid C) = f(C \cup \{c\}) - f(C)$$
This formulation naturally penalizes redundant courses that teach skills the student has already acquired.

### 4.6.2 Tier 2: Academic Eligibility (Filtering)

To respect the university's academic regulations, we prune the ranked candidates. Let $E(C)$ denote the eligible subset of courses. A course $c \in E(C)$ if and only if:
1. It has not been taken yet ($c \notin C$).
2. Its required elective group has not exceeded the mandatory credit requirements.
3. It satisfies prerequisite constraints.

The output of Tier 2 is a pruned and ranked list of candidates to fulfill graduation requirements.

### 4.6.3 Tier 3: Multi-Semester Planning via ILP

While Kahn's topological sort provides a greedy baseline for scheduling courses semester-by-semester, it lacks global optimality. We formulate the planning phase as an Integer Linear Programming (ILP) problem solved via CP-SAT.

Let $x_{c,\tau} \in \{0, 1\}$ be the decision variable indicating whether course $c$ is scheduled in semester $\tau$. Our objective is to maximize the time-discounted utility:
$$\text{Maximize} \quad \sum_{c} \sum_{\tau} \gamma^\tau \cdot \Delta(c \mid C) \cdot x_{c,\tau}$$
where $\gamma < 1$ acts as a discount factor to encourage high-utility core courses to be taken earlier.

**Subject to:**
1. **Assignment Constraint:** Each selected course must be assigned to exactly one semester.
   $$\sum_{\tau} x_{c,\tau} = 1 \quad \forall c$$
2. **Prerequisite Constraint:** If course $c_1$ is a prerequisite for $c_2$, it must be taken strictly before $c_2$.
   $$\sum_{\tau} \tau \cdot x_{c_1,\tau} < \sum_{\tau} \tau \cdot x_{c_2,\tau}$$
3. **Load Constraint:** The total credits in any semester must not exceed the maximum allowed limit.
4. **Policy Constraints:** Capstone courses (e.g., Graduation Thesis) are strictly bound to specific semesters ($\tau \ge 7$). Elective group mutex policies ensure a student does not mix courses from mutually exclusive specializations.

This three-tier approach guarantees that the generated roadmaps are not only highly relevant to the student's career goal but also academically rigorous and optimally scheduled.
