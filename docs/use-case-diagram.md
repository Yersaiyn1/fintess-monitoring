# Fitness Monitoring use cases

```mermaid
flowchart LR
    M[Member]
    T[Trainer applicant]
    V[Verified trainer]
    A[Administrator]
    subgraph App["Fitness Monitoring"]
        Sign([Register and sign in])
        Dash([View dashboard])
        Record([Save or import readings])
        Workout([Track workouts and filter history])
        Connect([Request a trainer connection])
        Decide([Accept or decline a connection request])
        End([End an active connection])
        Apply([Submit trainer application])
        Read([Review connected member progress and readings])
        Coach([Give feedback and assign plans])
        Plans([View feedback and complete plans])
        Review([Approve or reject trainer application])
    end
    M --- Sign & Dash & Record & Workout & Connect & End & Plans
    T --- Apply
    V --- Decide & End & Read & Coach
    A --- Review
```
