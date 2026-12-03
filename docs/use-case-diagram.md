# Fitness Monitoring use cases

```mermaid
flowchart LR
    P[Patient]
    D[Doctor applicant]
    V[Verified doctor]
    A[Administrator]
    subgraph App["Fitness Monitoring"]
        Sign([Register and sign in])
        Dash([View dashboard])
        Record([Save or import readings])
        Workout([Track workouts and filter history])
        Consent([Grant or revoke doctor access])
        Apply([Submit doctor application])
        Read([View permitted patient readings])
        Review([Approve or reject doctor application])
    end
    P --- Sign & Dash & Record & Workout & Consent
    D --- Apply
    V --- Read
    A --- Review
```
