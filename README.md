# Belgian League Fixture Scheduling

An optimization model for scheduling eight Belgian football clubs across 14 rounds. Each club plays every opponent once at home and once away. The model first minimizes the weighted penalty for unmet stakeholder requests, then minimizes consecutive home or away games.

**Optimization I project by Pablo Garma, Adam Bajer, and Noa Keseric**

## The optimized season

The model schedules **56 fixtures**, satisfies **56 of 60 requests**, and achieves an optimal penalty of **29 points** with **18 home/away breaks**. The clubs are real and the requests were created for this study.

![Home and away assignments across all 14 rounds](belgian_league/figures/home_away_schedule.png)

## Explore the project

| Resource | Contents |
|---|---|
| [Project poster](belgian_league/documents/Belgian_League_Poster.pdf) | A one-page overview |
| [Mathematical formulation](belgian_league/documents/Mathematical_Formulation.pdf) | Decision variables, constraints, and objectives |
| [Results and insights](belgian_league/documents/Results_and_Insights.pdf) | The optimized calendar, baseline comparison, and what-if scenarios |
| [Fixture list](belgian_league/results/usecase_schedule.csv) | All 56 matches by round |
| [Model and setup guide](belgian_league/README.md) | How to install dependencies, run the solver, and reproduce the results |
