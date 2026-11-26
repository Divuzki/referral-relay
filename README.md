# Referral Relay
A synthetic clinic work queue with a durable SQLite event journal. Run `python relay.py --payer poll` and `python relay.py --payer callback` with Python 3.11+. The output shows the coordinator's waiting queue, completed queue and source message for every step. Run `python -m unittest` for the shared adapter contract.

## Supported interactions
The in-process adapters demonstrate preauthorization Claim submission, inquiry, callback receipt, a request for documentation and resubmission. Bundles use a limited selection of R4 Claim, ClaimResponse and supportingInfo fields. In this fixture a partial outcome carries a document request and a complete outcome represents a fictional approval. Production mappings depend on the payer's adjudication content. This educational subset omits full profile validation, transport authentication and real clinical data. [PAS implementation guide](https://hl7.org/fhir/us/davinci-pas/).

## Decision record
Record incoming deliveries separately from applying transitions. An exact duplicate remains visible in the journal and cannot change the case twice. A reused message identifier with a different payload raises an error. After an ambiguous timeout, recover the accepted case using its original identifier.
