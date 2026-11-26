# Referral Relay
A synthetic clinic work queue with a durable SQLite event journal. Run `python relay.py --payer poll` and `python relay.py --payer callback` with Python 3.11+. The output shows the coordinator's waiting queue, completed queue and source message for every step. Run `python -m unittest` for the shared adapter contract.

## Supported interactions
The in-process adapters demonstrate preauthorization Claim submission, inquiry, callback receipt, a request for documentation and resubmission. Bundles use a limited selection of R4 Claim, ClaimResponse and supportingInfo fields. In this fixture a partial outcome carries a document request and a complete outcome represents a fictional approval. Production mappings depend on the payer's adjudication content. This educational subset omits full profile validation, transport authentication and real clinical data. [PAS implementation guide](https://hl7.org/fhir/us/davinci-pas/).

## Decision record
Record incoming deliveries separately from applying transitions. An exact duplicate remains visible in the journal and cannot change the case twice. A reused message identifier with a different payload raises an error. After an ambiguous timeout, recover the accepted case using its original identifier.

## Coordinator walkthrough
Run these commands in sequence; each command opens a fresh process. The clinic and simulated payer store their state separately.

```sh
python clinic.py submit --timeout
python clinic.py inquire
python clinic.py inquire
python clinic.py request-document
python clinic.py queue
python clinic.py attach
python clinic.py history
```

The second inquiry records a duplicate delivery. The document request remains visible until the coordinator attaches the fictional referral. Use --db to choose a new demo database.
