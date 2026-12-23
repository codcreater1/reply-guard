# Design

## Problem

A support bot answers from an order record, and sometimes its answer contradicts that record.
The mistake costs money or trust, and nobody sees it before the customer does. A guard that
runs on every reply has to be cheap, fast and quiet: a false alarm holds back a correct reply.

**Question:** how close does a LoRA-tuned 1.5B model get to a large hosted model on this one
check, and does it beat simple baselines?

## Task

Input: the order record, the customer's message and the bot's reply.
Output: JSON, `{"contradictions": [{"type": ..., "quote": ...}]}`.

| type | the sentence is wrong about |
|---|---|
| `status` | where the order stands |
| `date` | when it was ordered, shipped or delivered |
| `amount` | the total, the shipping fee or the refunded sum |
| `policy` | the length of the return window or the warranty |
| `item` | the product or the quantity |
| `action` | whether a refund, voucher or replacement was given |

An empty list is a correct and common answer.

## Decisions

**Extract sentences instead of answering "ok / not ok".** A yes/no classifier is easier to
train and score, but it cannot say what is wrong, so nobody can check it. A quote can be found
in the reply by code, which also exposes a quote the model made up.

**Contradicted, not unsupported.** "We are open until six" is not in the record, but it does not
contradict it. Flagging everything unsupported would flag most harmless sentences. The price:
an invented fact the record says nothing about passes through.

**Synthetic data.** There is no public set of support replies paired with order records, and
real ones are private. Generated data gives exact labels, but it is more regular than real
text. [Data](data.md) describes how the evaluation tries to expose that.

**LoRA on a small model instead of prompting a large one.** The large model is the comparison,
not the enemy. If it wins by a lot, that is the result.

## Non-goals

- Rewriting the reply. The guard points; a person or the bot corrects.
- Judging tone or helpfulness.
- Languages other than English.

## History

The first version checked internship reports. The method was the same, but a guard for bot
replies is useful to far more people, so the topic changed before any model was published.
