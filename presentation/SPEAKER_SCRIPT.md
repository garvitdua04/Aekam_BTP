# Speaker script: BTP-1 end-semester review

Deck: `AMHS_QiEA_BTP1_EndSem_Revised.pptx` (24 slides). Target: **about 21 minutes** plus questions.

Slides 2–8 are the introduction Prof. Thakur asked for (about 6.5 minutes). **If your slot is shorter**, keep slides 2–8 and cut time on slides 10, 12, 17 and 23: one sentence each saves about 2.5 minutes.

Each slide has three parts:
- **Say:** the words to speak. Read it aloud a few times, then say it in your own words. Don't read it off the screen.
- **Understand:** what is going on underneath, so you can handle questions.
- **If asked:** likely questions, with short answers.

---

## The whole talk in 30 seconds

Learn this first. Every slide supports one of these four sentences.

1. My first simulator (v1) could not tell the algorithms apart. I worked out why, and it was the testbed, not the code.
2. I rebuilt the testbed properly. I also changed the problem to routing **all vehicles together**, because for a single vehicle A* is already optimal.
3. In that joint problem, a QiEA with only 10 individuals finds better solutions faster than a GA of the same size. It also keeps its population diverse instead of converging prematurely.
4. In the live simulation this reduces blocking and stop-start events, and handles a stalled vehicle well. Turning that into more deliveries is next semester's work.

---

## Slide 1: Title (~20 s)

**Say:**
> "Good morning. My project is optimal path planning for automated material handling systems in semiconductor fabs using a quantum-inspired evolutionary algorithm, under Prof. Thakur. I'll start with why a chip factory needs this at all, then show what I've built since the mid-sem report: a working fab simulator, a new problem formulation, the QiEA itself, and the first measured results."

**Understand:** Keep it short. Don't explain anything yet.

---

## Slide 2: Semiconductor manufacturing in a nutshell (~55 s)

**Say:**
> "Before the algorithm, the factory. A chip is built layer by layer on a silicon wafer: deposit a film, print a pattern with lithography, etch, dope, polish, inspect, and then repeat for the next layer. That adds up to hundreds of steps. Each kind of step needs its own specialised machine, so the wafer is constantly moving between machines. It travels in a sealed box called a FOUP, because the environment has to stay clean. If a FOUP arrives late, a very expensive machine sits idle. So transport directly affects production capacity."

**Understand:**
- **The six pictures are a cross-section of the wafer.** Grey = silicon, blue = film, pink = light-sensitive resist, orange = doped regions, yellow = filled material.
- **Lithography** prints the pattern with light through a mask. **Etching** removes the film where the pattern is open. **Doping** implants ions to change the silicon's conductivity. **Polishing (CMP)** flattens the surface for the next layer.
- **It is a simplified loop.** The real order and number of steps vary from chip to chip.
- **The point of the slide:** many steps × different machines = constant transport. Late transport means idle machines.

**If asked:** *"Why not put all the machines in one line?"*
> "The wafer goes back to the same types of machine again and again, once per layer. So fabs group similar machines into bays and move the wafers between them."

---

## Slide 3: FOUP, OHT and a potential collision (~60 s)

**Say:**
> "Top left is the FOUP, a sealed carrier for up to 25 wafers. Top right is the OHT, the Overhead Hoist Transport vehicle. It runs on a track on the ceiling, stops above a machine, and lowers the FOUP onto the load port. The bottom picture is the same thing seen from above. Vehicle A picks up here and must drop off there; the blue line is its path. Vehicle B is leaving another bay and wants the same junction at the same moment. One of them must wait or take another route. Multiply this by up to a hundred vehicles and you have the path-planning problem."

**Understand:**
- **FOUP** = Front Opening Unified Pod. It keeps the wafers clean, and its door opens only at a machine.
- **OHT** = Overhead Hoist Transport. "Hoist" means it lowers the FOUP on belts, like a small crane.
- **"Potential collision":** in practice the vehicles don't crash, because one has to stop. The cost is waiting. My simulator never allows two vehicles in one cell.
- **This slide is the bridge** from the factory to your actual problem.

**If asked:** *"Do OHTs really collide?"*
> "Real vehicles have sensors and stop in time. The planning problem is to avoid those stops, because each one blocks the traffic behind it."

---

## Slide 4: What is an AMHS? (~50 s)

**Say:**
> "The complete transport system is called an AMHS, an Automated Material Handling System. It has four parts. One, the track network on the ceiling. Two, the OHT vehicles. Three, the load ports, where a FOUP is handed to a machine. Four, the dispatch system, which decides which vehicle takes which job and which route it follows. My project works on the routing part of number four. One physical point matters for everything that follows: an OHT is not a free robot. It cannot steer around an obstacle. It can only follow the rail and choose at a junction."

**Understand:**
- **Four components:** track, vehicle, load port, dispatch system. The numbers in the picture match the list.
- **Your project is the routing part of component 4.** Choosing *which vehicle* takes a job uses a simple rule (nearest idle vehicle), the same for every algorithm. Only the *route* choice differs, so the comparison is fair.
- **Track vs free robot:** a mobile robot can steer around an obstacle. An OHT can't, so a bad route choice can't be corrected until the next junction.

**If asked:** *"Do you also optimise dispatching?"*
> "No. I keep nearest-idle dispatch fixed for all routers, so any difference comes from routing."

---

## Slide 5: Track topology (~55 s)

**Say:**
> "This is a section of the track network I actually simulate. The track is divided into cells, and every cell has one permitted direction, shown by the arrows. Orange dots are forks, where a vehicle can choose. The horizontal rungs inside a bay are ladder connections; they let a vehicle cross over without going all the way around. Green squares are load ports. Now look at routes A and B. Each is the shortest route for its own vehicle, but they share the red stretch. That is where one vehicle's choice starts to affect the other."

**Understand:**
- **Cell:** the smallest piece of track; it holds one vehicle.
- **Fork vs merge:** at a fork a vehicle chooses; at a merge two tracks join and vehicles compete. Orange dots are forks.
- **Ladder connection (rung):** a shortcut across a bay.
- **Routes A and B are real.** They are computed on the testbed: 28 and 31 moves long, sharing 7 cells (the red stretch).
- **Alternative for A:** it could use the upper rung, which is longer but changes *when* it reaches the shared stretch.

**If asked:** *"Is this a real fab layout?"*
> "It's a stylised layout based on the standard spine-and-bay structure, not a specific company's fab."

---

## Slide 6: The testbed as a graph (~45 s)

**Say:**
> "This is the whole testbed: a central spine with six bays above and six below. It has 698 track cells, 74 decision points and 72 load ports. The spine is a one-way Manhattan grid, like one-way city streets, and the bays are ladders. Three words I will use from here on. A node is one track cell. An edge is a permitted move from one cell to the next. A path is an ordered sequence of connected nodes. So planning a route means finding a path in this directed graph."

**Understand:**
- **Node** = cell, **edge** = allowed move, **path** = ordered list of connected nodes. Use these words consistently from here on.
- **Directed graph:** edges have a direction because the track is one-way.
- **Numbers to remember:** 698 nodes, 74 forks, 72 load ports (and 772 edges).
- **Manhattan spine:** like one-way streets in a city grid; neighbouring lanes run in opposite directions.

**If asked:** *"Can every port reach every other port?"*
> "Yes. The graph is strongly connected, and an automated test checks that."

---

## Slide 7: Why path planning is physically challenging (~65 s)

**Say:**
> "Why not simply send every vehicle along its shortest route? Four physical reasons. One, no overtaking: if one vehicle stalls, everyone behind it waits. Two, congestion: if many vehicles choose the same good route, their junction becomes the bottleneck. Three, turning: in my simulator a straight cell takes one tick and a 90-degree turn takes two, and turns and stop-start motion also mean vibration. Four, conditions keep changing: new jobs arrive and a section can be blocked, so a route that was good a moment ago may no longer be good."

**Understand:**
- **Point at each picture as you talk.** This is the most visual slide, so don't read the text under it.
- **Tick:** one time step of the simulator. A straight cell takes 1 tick, a 90° turn takes 2.
- **"Locally optimal, globally bad":** each vehicle's choice is sensible alone, but together they create the jam.
- **How these map to what I measure:**

  | Constraint | Metric |
  |---|---|
  | No overtaking, congestion | Blocked vehicle-ticks |
  | Turning dynamics | 90° turns, stop-start events |
  | Dynamic conditions | Re-planning every 10 ticks; the fault experiment |

**If asked:** *"Do you model vibration physically?"*
> "No. I use the number of turns and stop-start events as proxies for vibration and energy."

---

## Slide 8: Why coordinated planning is necessary (~60 s)

**Say:**
> "This is the central idea of the project. On the left, each vehicle independently takes its own shortest route. They all meet at one junction, and the longer route stays empty. On the right, the fleet is planned together. The blue vehicles accept a slightly longer route, and the junction keeps moving. So we must optimise the movement of the entire fleet, not the distance of each vehicle. The planner has to balance delivery time, congestion, vibration and energy, and it has to answer in real time. That is the problem I solve with a quantum-inspired evolutionary algorithm. Now the technical part."

**Understand:**
- **This slide is the heart of the motivation.** Say the title sentence slowly.
- **The pictures illustrate the idea;** they are not simulation output. The measured evidence is on slides 15–19.
- **Why it's hard:** planning vehicles together means the number of combinations explodes (4¹⁰⁰ for 100 vehicles with 4 routes each). That is why a search algorithm like a QiEA is needed. Slide 13 makes this precise.

**If asked:** *"Does coordination always help?"*
> "No. With 20 or fewer vehicles there is almost nothing to coordinate, and my results show that. It matters when the track is crowded."

---

## Slide 9: Progress since mid-semester (~45 s)

**Say:**
> "That is the problem. Now, where the project stands. At mid-sem I had the problem formulation, the literature review, and a latency study arguing for a quantum-*inspired* rather than a real quantum approach. Since then I've moved from proposal to a working, benchmarked system. I first built a prototype, found that it couldn't separate the algorithms, and diagnosed why. Then I rebuilt the testbed, reformulated the problem, implemented the QiEA with fair baselines, and ran four experiments.
>
> In numbers: a 698-cell fab model, four routing algorithms behind one common interface, 1,640 seeded benchmark runs, and 13 automated tests that all pass. Next semester is about making the results conclusive and writing the thesis."

**Understand:**
- **The three columns:** they are the story of the whole project. Mid-sem was theory, BTP-1 was building and measuring, BTP-2 makes it conclusive.
- **1,640 runs:**
  - Optimiser benchmark: 6 fleet sizes × 25 runs × 10 optimiser variants = 1,500.
  - Closed loop: 6 × 5 seeds × 4 routers = 120.
  - Fault scenario: 4 routers × 5 seeds = 20.
- **"Seeded":** every run uses a fixed random seed, so it can be reproduced exactly.
- **"Tests":**
  - No two vehicles ever occupy the same cell, even with 100 OHTs.
  - The same seed gives identical results.
  - A* returns the true shortest path.
  - The optimisers respect their evaluation budget and never return a worse answer than they started with.

**If asked:** *"Why quantum-inspired and not real quantum?"*
> "My mid-sem latency study showed current quantum hardware and cloud access are far too slow for a dispatch cycle of around 0.1–1 s. A QiEA keeps the useful idea, a probabilistic superposition representation, but runs on a normal CPU in under a second."

---

## Slide 10: Step 1, the v1 prototype (~60 s)

**Say:**
> "The first thing I built was a v1 prototype: a 176-node ring-of-loops layout, a simulator, a live visualiser, and two routers. Static A* uses distance only. Dynamic A* also adds a congestion penalty. With 20 vehicles over 1,000 ticks, both gave *exactly* the same result: 297 deliveries, mean latency 65.20, and 1,556 blocked ticks, identical to every digit. When I increased the congestion weight to 10 or 20, Dynamic A* actually got *worse*, because all the vehicles reacted to the same signal and herded onto the same detour.
>
> Identical results to every digit meant the problem was structural, not a bug in A*. The right side shows the v1 layout next to the v2 layout I built to fix it."

**Understand:**
- **Why identical results are a red flag:** if two different algorithms produce identical behaviour, then either they always choose the same path or the difference never matters. Both turned out to be true (next slide).
- **"Herding":** every vehicle sees the same congestion number and makes the same decision at the same time. The detour becomes the new jam. This is a classic failure of selfish, independent rerouting, and the reason for coordinating vehicles jointly.
- **Presenting a failure is a strength here.** It shows you validated your own testbed instead of trusting it.

**If asked:** *"Is this the same code as now?"*
> "No. v1 was the prototype from the first half of the semester. I rebuilt everything cleanly for v2 using what I learned."

---

## Slide 11: Diagnosis, four causes (~70 s)

**Say:**
> "I found four structural causes.
>
> One: there were no real alternatives. Between a pair of load ports there were on average only 1.07 routes within 10% of the shortest. So any sensible router picks the same path.
>
> Two: the cost didn't match simulated time. A* minimised geometric length, but vehicles moved one edge per tick regardless of the edge's length. The router was optimising something the simulator didn't measure.
>
> Three: the congestion signal was broken. Dwell counters only ever increased and never decayed, and a log1p transform compressed them, so congestion weights up to 5 changed nothing.
>
> Four, and most important: the wrong problem for an evolutionary algorithm. For a single vehicle with an additive cost, A* is *provably* optimal. A QiEA can at best tie it. So the QiEA has to solve a problem where independent A* is *not* optimal. That's routing the whole fleet jointly."

**Understand:**
- **Point 1, routes within +10%:** the count of near-shortest routes. If it's ~1, there is nothing to choose between.
- **Point 2:** a long edge and a short edge both took one tick, so "shortest in metres" ≠ "fastest in ticks".
- **Point 3, log1p:** log1p(x) = log(1+x). It grows very slowly, so big congestion differences became tiny cost differences. A counter that never decays also reflects congestion from long ago, not now.
- **Point 4 is the intellectual core of the project.**
  - A* is optimal for one vehicle on a fixed cost map.
  - But vehicle A's route choice changes the congestion vehicle B sees. The total cost is not just the sum of independent shortest paths.
  - That coupling makes the problem combinatorial (exponentially many combinations) and NP-hard. That is exactly where evolutionary algorithms make sense.

**If asked:** *"Couldn't you just fix the congestion weight?"*
> "I tried weights up to 20, and it got worse, through herding. Fixing the weight doesn't fix point 1 (no alternatives) or point 4 (single-vehicle A* is already optimal)."

---

## Slide 12: Step 2, the v2 testbed (~60 s)

**Say:**
> "So I rebuilt the testbed to match the physics. Every track cell has unit length, so one cell per tick is now consistent with route length. The layout is a one-way Manhattan grid spine with ladder-style bays: 698 cells, 74 decision points where a vehicle can choose, and 72 load ports. Now there are 3.7 near-shortest routes per port pair instead of 1.07.
>
> Movement is realistic. Vehicles move in trains, so a follower can enter a cell vacated in the same tick, and a 90-degree turn takes 2 ticks. Congestion is an exponentially decaying average of blocked vehicles per cell. That's the same S(3) congestion channel used by Ao et al. There are Poisson job arrivals, vehicle faults, and all the metrics from the objectives. Tests guarantee zero collisions even at 100 vehicles."

**Understand:**
- **Manhattan grid:** like Manhattan streets, alternating one-way lanes. This gives many routes of almost the same length, so route choice actually matters.
- **Ladder bays:** bay loops with "rungs" (shortcuts) across them, giving more choices inside a bay.
- **Decision point (fork):** a cell with more than one outgoing track. Only here can a vehicle change its route.
- **EMA (exponential moving average):** each tick, new value = 0.95 × old + 0.05 × (is a vehicle blocked here now?). Old congestion fades away and recent congestion dominates, which fixes cause 3.
- **Poisson jobs:** transport requests arrive randomly at a fixed average rate, the standard model for random arrivals.
- **Train motion:** without it, a queue of vehicles moves one vehicle per tick even when they could all move together. That inflates blocking artificially (another v1 flaw).

**If asked:** *"Is this a real fab layout?"*
> "It's a stylised layout in the standard spine-and-bay (interbay/intrabay) structure, sized so 100 vehicles occupy about 14% of the track. It's not a specific company's fab. That's a fair limitation."

---

## Slide 13: Step 3, the formulation (~75 s)

**Say:**
> "Here's the formulation. Each vehicle gets k equals 4 candidate routes to its destination. The decision variable g-i says which of its four routes vehicle i takes. So with N vehicles there are 4 to the N joint choices; for 100 vehicles that's about 10 to the 60.
>
> The cost has two parts. The first is the sum over vehicles of each route's own cost: free-flow travel time, plus alpha times the number of turns, plus beta times the congestion along the route, plus any known stall. The second is gamma times the number of space-time conflicts, meaning two vehicles predicted to want the same cell at the same tick, over a 60-tick horizon. Conflicts further in the future are discounted by d to the t, because predictions get less reliable.
>
> Candidate routes come from Yen's k-shortest-paths algorithm. Genome zero, where every vehicle takes its own best route, is exactly the uncoordinated A* solution. So any improvement over genome zero is a gain from coordination.
>
> This also fixes the mid-sem formulation. That one selected track segments with no guarantee they form a connected path. Here every solution is a valid set of paths by construction. This is the multiple-choice knapsack problem."

**Understand:**
- **Multiple-choice knapsack (MCKP):** items are grouped into classes, and you must pick **exactly one item from each class**.
  - Class = vehicle; item = one of its 4 routes.
  - The coupling (conflict) term makes it harder than the textbook MCKP. That's fine, the name describes the decision structure.
- **Why the mid-sem version was flawed:**
  - The 0-1 knapsack picked a yes/no for each track segment.
  - The chosen segments could be scattered and not form a path from A to B.
  - Picking whole routes removes that problem entirely.
- **Yen's algorithm:** finds the 1st, 2nd, …, k-th shortest *loopless* paths.
  - We generate 6 and keep the best 4.
  - "Forced prefix": a vehicle can only change course at its next fork, so the route is fixed up to there.
  - The rest is cached so it's not recomputed every time.
- **Space-time conflict:** we simulate each vehicle moving freely along its chosen route ("free-flow") over the next 60 ticks. Wherever two vehicles land on the same cell at the same tick, that's a conflict.
- **Vectorised NumPy:** the whole population is evaluated in one batch of array operations instead of Python loops. That's what makes 300 evaluations fit in well under a second.
- **Parameters:**

  | Symbol | Value | Role |
  |---|---|---|
  | α | 2 | Weight on turns |
  | β | 6 | Weight on congestion |
  | γ | 4 | Weight on conflicts |
  | d | 0.97 | Per-tick discount on future conflicts |
  | Horizon | 60 ticks | How far ahead conflicts are predicted |

**If asked:**
- *"Why only 4 routes?"*
  > "4 = 2 Q-bits per vehicle. With 3.7 near-shortest routes on average, 4 covers the meaningful alternatives. Tuning k is in the BTP-2 plan."
- *"Why not solve exactly?"*
  > "4^100 is far beyond enumeration, and it has to be solved every 10 ticks in milliseconds."

---

## Slide 14: Step 4, the Adaptive QiEA (~90 s). Know this one best.

**Say:**
> "The algorithm is Han and Kim's QiEA, with ideas from my mid-sem literature review added.
>
> One, encoding. Each vehicle has 2 Q-bits, which together select one of its 4 routes. A Q-bit is not 0 or 1; it holds an angle theta, and the probability of observing 1 is sine-squared theta. So one individual represents a probability distribution over many possible solutions, not a single solution. I Gray-code the bits so that 00 is the vehicle's best individual route.
>
> Two, warm start. Instead of starting every Q-bit at 50-50, I initialise theta from route quality using van Dam et al.'s logistic formula. Good routes start likely; much worse routes start unlikely.
>
> Three, the loop. Observe, meaning collapse each Q-bit to a 0 or 1 to get actual route choices. Evaluate the whole batch. Then apply a rotation gate that turns each theta slightly toward the best solution found. The step size decays adaptively, and an epsilon clamp stops any probability from reaching exactly 0 or 1, so the search never freezes. Individuals also share their best solutions through migration.
>
> Four, copula collapse. That's the problem statement's 'collapse mechanism'. For pairs of vehicles that clash, I sample their decisions jointly with an anti-correlated copula, so it's more likely that one of them yields, rather than both or neither.
>
> For a fair comparison, the GA uses the same encoding and the same fitness, every method gets an identical evaluation budget, and the QiEA uses only 10 individuals."

**Understand:**
- **Q-bit in one line:** a Q-bit is a coin with an adjustable bias.
  - θ = 0 → always 0; θ = 90° → always 1; θ = 45° → 50/50.
  - P(1) = sin²θ, P(0) = cos²θ. The two probabilities add to 1, like quantum amplitudes |α|² + |β|² = 1. That's the "quantum-inspired" part.
- **Observe / collapse:** flip each biased coin to get a concrete 0/1 string, i.e. a concrete route per vehicle. Doing this 10 times gives 10 candidate solutions per generation.
- **Rotation gate U(Δθ):** after evaluating, nudge each θ a small angle Δθ toward the bit value in the best solution so far. Over generations, the coins become biased toward good solutions.
  - This is learning a probability distribution, not mutating individuals.
  - Formally, the QiEA is an *estimation-of-distribution algorithm*. That's the BTP-2 theory chapter.
- **Why diversity is preserved:** a GA population of 10 can quickly become 10 copies of one solution, after which nothing new is explored. A Q-bit at 0.9/0.1 still produces the "other" value 10% of the time.
- **Adaptive Δθ:** big steps early (explore) and small steps later (fine-tune). The step decays from 0.05π to 0.005π.
- **ε-clamp:** probabilities are kept between 0.005 and 0.995. It is the QiEA's equivalent of mutation.
- **Gray code:** adjacent codes differ by one bit (00, 01, 11, 10), so flipping one bit moves to a "neighbouring" route choice. 00 = best route, so the all-zeros solution is the uncoordinated A* baseline.
- **Warm start:** van Dam's logistic p = 1 / (1 + C·e^(−k(q − q*))) turns "how much worse than the best is this route" into a starting probability.
- **Migration (Han & Kim):** the 10 individuals are in groups of 5.
  - Local migration: share the group's best solution within the group every generation.
  - Global migration: share the overall best every 5 generations.
  - The rotation gate steers toward these shared best solutions.
- **FGM copula, θ = −1:** a copula builds a joint distribution from two separate probabilities.
  - FGM: C(u,v) = uv[1 + θ(1−u)(1−v)].
  - With θ = −1 the two "deviate from my best route" decisions are negatively correlated. If vehicle A deviates, B is less likely to, and vice versa. Exactly one yielding is what resolves a clash cheaply.
- **Rolling horizon (notes):** every 10 ticks, the router re-solves the joint problem for all moving vehicles, with 300 evaluations. A change takes effect at each vehicle's next fork.

**If asked:**
- *"How is this different from a GA?"*
  > "A GA stores explicit solutions and recombines them. The QiEA stores one probability per bit and samples from it. It learns *where* good solutions are, which keeps exploring with a tiny population."
- *"What's quantum about it?"*
  > "Only the representation and the rotation operator are borrowed from quantum computing. It's a classical algorithm; there is no entanglement or speed-up. I say 'inspired' deliberately."
- *"Why 10 individuals?"*
  > "The problem statement claims 10–20 Q-bit individuals match much larger classical populations. A population of 10 also fits the real-time budget: 30 generations = 300 evaluations."

---

## Slide 15: Result 1, convergence speed (~75 s)

**Say:**
> "Result one. I froze snapshots of the simulator at each fleet size and gave each optimiser the same budget. That's 5 snapshots times 5 seeds, so 25 runs per point. The y-axis is the cost reduction relative to the uncoordinated A* assignment.
>
> At 300 evaluations, which is the budget that fits in real time, the QiEA beats the GA of the same population size at 60, 80 and 100 vehicles. At 80 vehicles it's 2.56% versus 2.01%. The QiEA was better in 17 to 20 of the 25 paired runs, and the Wilcoxon signed-rank test gives p-values of 0.0006, 0.02 and 0.0005, so these differences are statistically significant.
>
> To be honest about it: at 2,000 evaluations the GA catches up and they reach the same quality. So the QiEA's advantage is *speed*, which is exactly what matters in real time. Large-population GAs, 50 or 100, barely move at 300 evaluations because they've only had 3 to 6 generations. And with 20 or fewer vehicles there are no conflicts to fix, so everything is zero."

**Understand:**
- **What "% improvement" means:** how much lower the joint cost F is than genome 0 (everyone on their own shortest route). It's a modest number (1–3%) because most of the cost is travel time that no route choice can remove. Conflicts are at most about 10–17% of the cost at N = 60–100.
  - The *conflict* reduction is larger: roughly 40–50% of predicted conflicts are removed at N = 60–100. That figure is for the 2,000-evaluation budget, not 300.
- **Wilcoxon signed-rank test:**
  - It compares paired measurements. Here QiEA and GA are each run on the same snapshot with the same seed.
  - It asks whether one is systematically higher, without assuming a normal distribution.
  - p < 0.05 is the usual threshold for "significant".
- **Why N ≤ 20 is zero:** few vehicles on 698 cells almost never meet, so the best joint solution is genome 0.
- **Why random search is zero:** a random assignment moves most vehicles off their best route, which is almost always worse than genome 0.
- **Why the curve is not monotonic in N:** the gain is larger at N = 80 than at 100. I haven't isolated the cause. A plausible reason is that on a more crowded track the alternative routes are busy too. If asked, say it's a hypothesis.

**If asked:**
- *"Only 1–3%?"*
  > "Yes, of the total cost, and most of that cost is unavoidable travel time. With 2,000 evaluations, 40 to 50% of the predicted conflicts are removed. In the live simulator, with the 300-evaluation budget, blocking falls by 21% at 100 vehicles."
- *"Are 25 runs enough?"*
  > "For this paired test, the p-values are small. The closed-loop results use only 5 seeds, and I say so on the limitations slide."

---

## Slide 16: Result 2, diversity (~50 s)

**Say:**
> "Result two explains *why*. The left plot is convergence at 80 vehicles; the dashed line is the real-time budget of 300 evaluations. The right plot is population diversity, measured as entropy normalised from 0 to 1.
>
> The GA with 10 individuals loses almost all its diversity within about 100 evaluations. All its individuals become the same, which is premature convergence, and after that it can only improve by mutation. The QiEA's Q-bit entropy decays gradually, so 10 individuals keep exploring. That's the central claim of the problem statement, that superposition counters premature convergence, now actually measured."

**Understand:**
- **Entropy:** a measure of uncertainty or spread. 1 = maximally spread (all choices equally likely); 0 = everything identical.
  - For the GA: how varied the gene values are across the 10 individuals.
  - For the QiEA: how spread the probability distribution encoded by the Q-bits is.
- **The two are not identical measures** (empirical vs model-based), so compare the *shape*: GA collapses fast, QiEA decays slowly. Mention this only if asked.
- **This slide directly answers a thesis objective:** "QiEA diversity and premature convergence".

---

## Slide 17: Result 3, ablation (~50 s)

**Say:**
> "Result three is an ablation. I add one component at a time to see what each contributes. Vanilla QiEA, starting all Q-bits at 50-50, gets zero improvement at the real-time budget. Adding the warm start jumps it to 2.14% at 80 vehicles, so the warm start is essential. Adaptive step size helps further at small budgets, to 2.42%. The copula collapse is neutral in its current form. And one variant I tried, re-superposing the clashing vehicles' Q-bits back to 50-50, actually *hurt*, because predicted conflicts are a noisy signal. I report that as a negative result."

**Understand:**
- **Ablation:** remove or add components one at a time to measure each one's contribution. A0 → A4 is a ladder.

  | Rung | N = 80, 300 evals |
  |---|---|
  | A0 vanilla | 0.00% |
  | A1 + warm start | 2.14% |
  | A2 + adaptive Δθ | 2.42% |
  | A3 + copula (full) | 2.56% |
  | A4 + re-superpose | 2.10% |

- **Why vanilla fails:** at 50-50, a random sample moves about 75% of vehicles off their best route (each vehicle has a 1-in-4 chance of route 0). That's terrible. It wastes the whole budget getting back to "mostly best routes".
- **A2 → A3 (+0.14 points):** within the error bars and inconsistent across N, so "neutral" is the honest word.
- **Why negative results matter:** reporting what didn't work shows rigour, and tells BTP-2 where to improve (e.g. choosing copula pairs from a conflict graph).

**If asked:** *"So is the copula useless?"*
> "In its current form, pairs come from predicted conflicts, which are noisy. BTP-2 will try selecting pairs from a conflict graph."

---

## Slide 18: Result 4, closed loop (~65 s)

**Say:**
> "Result four puts the routers into the live simulator: 1,500 ticks, fleets from 10 to 100, 5 seeds each. Here the joint router replans every 10 ticks with 300 evaluations.
>
> At 100 vehicles, Joint-QiEA versus Static A* reduces blocked vehicle-ticks by 21% and stop-start events by 17%. That means smoother traffic, less energy and less jerk on the wafers. But deliveries are unchanged, and turns go *up* by 6%, because coordination sends some vehicles on alternative routes that have more corners. One joint re-plan takes about 450 milliseconds on average, which is within a one-second dispatch cycle. Joint-GA behaves similarly."

**Understand:**
- **Closed loop vs the previous slides:** slides 15–17 are "offline": one frozen snapshot, optimised once. Here the decisions actually affect the future traffic, which is the real test.
- **Blocked vehicle-ticks:** each tick a vehicle wants to move but can't, counts 1. It is the main congestion metric.
- **Stop-start events:** a moving vehicle having to stop. This is a proxy for energy and vibration.
- **Why throughput doesn't rise:** jobs are not the limit. About 520 jobs are still waiting at the end at N = 100, so the vehicles are the bottleneck. But blocking is only about 7% of vehicle time. Cutting it by 21% frees about 1.5% of vehicle time, and the coordinated routes spend some of that on extra turns. The net effect on deliveries is about zero.
- **Why turns rise:** the alternative routes that avoid conflicts often have extra corners. That's a real trade-off between congestion and vibration, which motivates the BTP-2 multi-objective (Pareto) variant.
- **Why Joint-GA ≈ Joint-QiEA here:** blocking falls by 16% with Joint-GA and 21% with Joint-QiEA, but with 5 seeds the confidence intervals overlap. So don't claim that QiEA beats GA in closed loop.

**If asked:**
- *"So what's the benefit if throughput is the same?"*
  > "Less blocking and fewer stop-starts mean less vibration and energy at the same throughput, which matters for yield. And under faults (next slide) the benefit is large. Converting it into throughput is a BTP-2 goal."
- *"Is it real time?"*
  > "At 100 vehicles one joint re-plan takes about 450 ms on average, and 95% finish within about 660 ms. That fits a 1-second cycle but not a 100-millisecond one. It's unoptimised Python, so there is room to speed it up."

---

## Slide 19: Result 5, the fault scenario (~55 s)

**Say:**
> "Result five is a fault scenario from Ao et al.: a vehicle stalls on the main spine for 300 ticks, with 60 vehicles in the system. Static A* doesn't know about the stall, by design, so vehicles keep queuing behind it: 15,001 blocked vehicle-ticks and only 465 deliveries. Dynamic A* sees it and reroutes: 2,495 blocked, 573 deliveries. Joint-QiEA has the least blocking, 2,041, with the same 573 deliveries.
>
> To be clear, most of that gain comes from fault *awareness*, which Dynamic A* also has. Coordination adds about a further 18% reduction in blocking on top."

**Understand:**
- **The left plot:** blocking over time. The grey band is the stall period, where Static A*'s curve explodes. Bars on the right are deliveries.
- **The honest framing is important:** a sharp examiner will point out that Dynamic A* gets most of the benefit. Say it first.
- **The extra 18%:** (2,495 − 2,041) / 2,495 ≈ 18%. Dynamic A* reroutes everyone selfishly onto the same bypass (the herding problem again). The joint router spreads them across bypasses.

**If asked:** *"Isn't it unfair that Static A* doesn't see the fault?"*
> "It's the reference for 'no information'. The fair comparison is Dynamic A* vs Joint-QiEA, which both see the same information."

---

## Slide 20: Live demo (~45 s, let the GIF play)

**Say:**
> "This is the visualiser: the same fab, same seed, same fault, side by side. Left is Static A*, right is Joint-QiEA. Track colour shows live congestion. Filled dots are vehicles carrying a FOUP. The black cross is the stalled vehicle. [pause] You can see the queue building behind the stall on the left, while on the right vehicles divert before they reach it."

**Understand:**
- The GIF plays only in **Slide Show mode**. Test this on the presentation laptop beforehand.
- If it doesn't play, describe it using the congestion curve on slide 19.
- Point with the cursor at the cross and the queue behind it.

---

## Slide 21: Honest limitations (~45 s)

**Say:**
> "Before the plan, here is what these results do *not* show yet. One, the closed-loop results use only 5 seeds, so they're preliminary. Two, the QiEA's advantage is speed, not final quality. Three, smoother flow hasn't yet become more deliveries. Four, conflicts are predicted from free-flow motion, which only approximates real delays. Five, I haven't yet compared against Cooperative A*, the strongest classical multi-agent pathfinding method. Each of these is in next semester's plan."

**Understand:** stating limitations yourself takes the sting out of examiner questions and makes the positive results credible. Don't apologise; state them calmly.
- **Free-flow proxy:** the fitness assumes vehicles move without waiting. In reality one delay causes knock-on delays, so predicted conflicts are an approximation.
- **Cooperative A* (Silver 2005):** vehicles plan one at a time in space-time. Each reserves the cells and times it will use, and the next vehicle plans around those reservations. It's the standard multi-agent pathfinding (MAPF) baseline, and the honest rival to the joint QiEA.

---

## Slide 22: BTP-2 plan (~45 s)

**Say:**
> "Next semester goes from preliminary to conclusive. In January, a full statistical campaign with 30 seeds per point, Wilcoxon and Friedman tests and effect sizes. In February, the Cooperative A* baseline and all three of Ao et al.'s fault scenarios. In March, the algorithm: replanning triggered by events instead of a fixed clock, tuning the horizon and k, conflict-graph copula pairs, and a time-versus-vibration multi-objective variant. In April, a theory chapter treating the QiEA as an estimation-of-distribution algorithm and analysing its entropy dynamics, then the thesis and a live demo for the viva."

**Understand:**
- **Friedman test:** a non-parametric test comparing more than two methods across the same set of runs. It's used when Wilcoxon's two-way comparison isn't enough.
- **Effect size:** *how big* a difference is, not just whether it's significant.
- **Event-triggered replanning:** replan when something happens (new job, fault, conflict detected) instead of every 10 ticks.
- **Pareto variant:** instead of a single weighted cost, find the set of trade-offs between travel time and number of turns.

---

## Slide 23: References (~10 s)

**Say:**
> "These are the core references. Agrawal and Heragu is a survey of material handling in 300-millimetre fabs, Han and Kim is the original QiEA, and Silver is next semester's Cooperative A* baseline."

**Understand:** Agrawal & Heragu 2006 supports the new introduction. Skim its abstract before presenting, since you may be asked about it. Han & Kim 2002 was missing from the mid-sem report and has been added. If someone asks what Wilkening et al. contributed, say: "the quantum tree generator for knapsack, which framed the problem as a knapsack in my mid-sem."

---

## Slide 24: Summary (~30 s)

**Say:**
> "To summarise. I diagnosed why the first prototype couldn't separate the algorithms, and rebuilt the testbed to fix it. I reformulated routing as a joint multiple-choice knapsack, where a QiEA is actually meaningful. With just 10 individuals, the QiEA converges significantly faster than a same-size GA at the real-time budget and keeps its population diverse. In simulation, coordination cuts blocking and stop-start events, and turning that into throughput is next semester's target. Thank you. I'm happy to take questions."

---

## Quick-reference numbers

| What | Number |
|---|---|
| v1 layout | 176 nodes, 192 edges, 16 forks |
| v1 result (both A*) | 297 deliveries, latency 65.20, 1,556 blocked |
| v2 layout | 698 cells, 74 forks, 72 load ports |
| Routes within +10% | v1 1.07, v2 3.7 |
| Candidates per vehicle | k = 4 (2 Q-bits) |
| QiEA | Population 10, 30 generations, 300 evaluations |
| Replanning | Every 10 ticks, 60-tick horizon |
| QiEA vs GA-10, 300 evals | N = 60: 1.36 vs 0.93% (p = 0.0006); N = 80: 2.56 vs 2.01% (p = 0.02); N = 100: 1.61 vs 1.29% (p = 0.0005) |
| Ablation, N = 80 | Vanilla 0 → warm start 2.14 → adaptive 2.42 → copula 2.56; re-superpose 2.10 |
| Closed loop, N = 100 vs Static | Blocking −21%, stop-starts −17%, deliveries −0.2%, turns +6%; about 450 ms per joint re-plan |
| Fault, N = 60 (blocked / deliveries) | Static 15,001 / 465; Dynamic 2,495 / 573; Joint-QiEA 2,041 / 573 |

## Tough questions to prepare for

1. **"Why not just use Cooperative A* or a MAPF solver?"**
   > "That's the right comparison and it's in BTP-2. The QiEA's strength is that it optimises a global cost, including congestion and turns, not just collision avoidance, and it doesn't depend on the order vehicles are planned in."
2. **"Is the QiEA really better than a GA?"**
   > "Faster at a small population and a real-time budget, significantly so at 60–100 vehicles. Not better in final quality at large budgets. I state that explicitly."
3. **"Where's the quantum?"**
   > "Representation and operators only. It's a classical probabilistic algorithm. The mid-sem latency study is why I didn't use real quantum hardware."
4. **"Your improvement is only 2%."**
   > "Of total cost, yes, and most of that cost is travel time nobody can avoid. What coordination can change is the conflicts, and in the live simulator blocking falls by 21% at 100 vehicles."
5. **"Why does throughput not improve?"**
   > "Blocking is only about 7% of vehicle time at 100 vehicles. Removing a fifth of it frees about 1.5%, and the extra turns use up some of that. To raise deliveries I need to improve the rest too, for example empty travel and turns. That's BTP-2."
6. **"How do you know the simulator is right?"**
   > "13 automated tests: no collisions at 100 vehicles, determinism, A* matching NetworkX's shortest path, valid decoding, and conflict detection on a constructed case. And v1's failure taught me to validate the testbed first."
7. **"Why did vanilla QiEA get zero?"**
   > "Starting at 50-50 puts about 75% of vehicles on a non-best route, which is far worse than the baseline. 300 evaluations aren't enough to recover. The warm start fixes that."
8. **"What does the professor's group / physics have to do with this?"** If it comes up:
   > "The Q-bit representation, the rotation gate and the entropy analysis are where the physics enters. The theory chapter connects QiEA dynamics to probability amplitudes and entropy."
