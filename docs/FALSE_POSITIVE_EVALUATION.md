# FR72 False-Positive Evaluation

## Objective
Evaluate whether normal file activity causes unnecessary security alerts.

## Test Environment
- Operating System: Windows 11
- Monitoring Scope: FR72 test_files directory
- Detection Window: 10 seconds
- Medium Risk Threshold: 4
- High Risk Threshold: 8
- Minimum Files for Burst: 3

## Test Cases

| ID | Activity | Expected Behaviour |
|---|---|---|
| FP-01 | Create one normal text file | Low risk |
| FP-02 | Edit one normal text file | Low risk |
| FP-03 | Open and read normal files | No unnecessary high-risk alert |
| FP-04 | Create a few files slowly | No high-risk alert |
| DET-01 | Rapid multiple-file modifications | Suspicious activity detected |
| DET-02 | Suspicious file-extension rename | High-risk alert according to detection rules |

## Evaluation Record

| Test ID | Actual Result | Status | Evidence |
|---|---|---|---|
| FP-01 | Pending | Pending | |
| FP-02 | Pending | Pending | |
| FP-03 | Pending | Pending | |
| FP-04 | Pending | Pending | |
| DET-01 | Pending | Pending | |
| DET-02 | Pending | Pending | |

## Conclusion
The evaluation compares ordinary file operations with controlled suspicious
file activity. Final conclusions will be recorded after all test cases have
been executed and their results verified.

No real ransomware or destructive payload is used.
