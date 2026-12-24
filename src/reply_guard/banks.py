"""Sentence material for the synthetic replies, kept apart by split.

No template or product appears in more than one split; a test enforces it. A claim template
says nothing about whether its claim is true. The generator fills the same template with a
true or a false value, so only the order record can tell them apart.
"""

from __future__ import annotations

# singular|plural
ITEMS = {
    "train": [
        "desk lamp|desk lamps",
        "wool blanket|wool blankets",
        "coffee grinder|coffee grinders",
        "backpack|backpacks",
        "phone case|phone cases",
        "yoga mat|yoga mats",
        "table fan|table fans",
        "wall clock|wall clocks",
        "water bottle|water bottles",
        "wireless mouse|wireless mice",
        "cutting board|cutting boards",
        "tent|tents",
        "bike helmet|bike helmets",
        "notebook stand|notebook stands",
        "rain jacket|rain jackets",
        "toaster|toasters",
        "picture frame|picture frames",
        "board game|board games",
    ],
    "valid": [
        "garden chair|garden chairs",
        "hair dryer|hair dryers",
        "chess set|chess sets",
        "travel pillow|travel pillows",
    ],
    "test": [
        "electric kettle|electric kettles",
        "running belt|running belts",
        "bookshelf|bookshelves",
        "guitar stand|guitar stands",
        "ceramic vase|ceramic vases",
        "bluetooth speaker|bluetooth speakers",
        "sleeping bag|sleeping bags",
    ],
}

OPENINGS = {
    "train": [
        "Hello, and thank you for your message.",
        "Hi there!",
        "Thanks for getting in touch.",
        "Good morning, I am happy to help.",
        "Thank you for contacting us.",
        "I have looked at your order.",
    ],
    "valid": ["Dear customer, thank you for writing.", "Hello! Let me check that for you."],
    "test": [
        "Hey, good to hear from you.",
        "Many thanks for your patience.",
        "I pulled up your order.",
    ],
}

CLOSINGS = {
    "train": [
        "Let me know if you have any other questions.",
        "Have a lovely day!",
        "We are here if you need anything else.",
        "I hope this helps.",
        "Just reply to this message if something is unclear.",
    ],
    "valid": ["Is there anything else I can do for you?", "Take care!"],
    "test": ["Give us a shout if anything else comes up.", "All the best from the support team."],
}

QUESTIONS = {
    "train": [
        "Where is my order?",
        "When did I order this and what did I pay?",
        "Can I still send it back?",
        "I was told I have {days} days to return it. Is that right?",
        "I think I paid {money}. Can you check?",
        "Did my refund go through?",
        "I have been waiting for a long time. What is happening?",
        "Someone said it would arrive on {date}. Is that true?",
        "How long is the warranty?",
    ],
    "valid": [
        "Could you give me an update on my order?",
        "Is {money} the correct total?",
        "What are my options if I do not like it?",
    ],
    "test": [
        "Any news about my parcel?",
        "My friend got {days} days for returns. Do I get the same?",
        "I expected it on {date}, what went wrong?",
        "Please summarise my order for me.",
        "What happens if it breaks?",
    ],
}

# {v} is a value that may be true or false. The key after the topic says which value.
# Policy and item sentences are used for cancelled orders too, so they must not presuppose that
# something was packed or will arrive.
CLAIMS = {
    "train": {
        "date.ordered": [
            "You placed this order on {v}.",
            "Your order was placed on {v}.",
            "We received your order on {v}.",
            "The order dates from {v}.",
            "I can see an order from {v}.",
        ],
        "date.shipped": [
            "Your parcel left our warehouse on {v}.",
            "We shipped the order on {v}.",
            "It was handed to the carrier on {v}.",
            "The shipping date was {v}.",
            "Your order was sent out on {v}.",
        ],
        "date.expected": [
            "It should arrive on {v}.",
            "The expected delivery date is {v}.",
            "Delivery is planned for {v}.",
            "You can expect the parcel on {v}.",
            "The parcel is due on {v}.",
        ],
        "date.delivered": [
            "It was delivered on {v}.",
            "The carrier delivered your parcel on {v}.",
            "The parcel reached you on {v}.",
            "Delivery took place on {v}.",
            "According to the carrier, you received it on {v}.",
        ],
        "amount.total": [
            "You paid {v} in total.",
            "The total for this order was {v}.",
            "Your order came to {v}.",
            "We charged {v} to your card.",
            "The invoice shows a total of {v}.",
            "The full price including shipping was {v}.",
        ],
        "amount.shipping": [
            "Shipping cost {v}.",
            "The shipping fee was {v}.",
            "You paid {v} for shipping.",
            "{v} of the total was for shipping.",
        ],
        "amount.refund": [
            "Your refund of {v} has been issued.",
            "We have refunded {v} to you.",
            "The refunded amount is {v}.",
            "{v} went back to your account as a refund.",
        ],
        "policy.return": [
            "You can return the item within {v} of delivery.",
            "The return window is {v}.",
            "You have {v} to send it back.",
            "Returns are accepted for {v} after delivery.",
            "If you change your mind, you can send it back within {v}.",
            "Our return period for this order is {v}.",
        ],
        "policy.warranty": [
            "The warranty lasts {v}.",
            "Your product has a warranty of {v}.",
            "The product is covered by warranty for {v}.",
            "You get {v} of warranty.",
            "The warranty period for this item is {v}.",
        ],
        "item": [
            "Your order contains {v}.",
            "You ordered {v}.",
            "The order is for {v}.",
            "I see {v} in your order.",
            "This order includes {v}.",
            "You bought {v} from us.",
        ],
    },
    "valid": {
        "date.ordered": ["The order was made on {v}.", "Your purchase dates back to {v}."],
        "date.shipped": ["We dispatched it on {v}.", "The carrier collected it on {v}."],
        "date.expected": [
            "The carrier estimates delivery on {v}.",
            "It is scheduled to reach you on {v}.",
        ],
        "date.delivered": [
            "The delivery was completed on {v}.",
            "It arrived at your address on {v}.",
        ],
        "amount.total": ["The amount you paid is {v}.", "Your payment was {v}."],
        "amount.shipping": ["The delivery charge was {v}."],
        "amount.refund": ["You were refunded {v}."],
        "policy.return": [
            "It can be returned for {v} once you have it.",
            "Your right to return ends after {v}.",
        ],
        "policy.warranty": ["Warranty claims are possible for {v}."],
        "item": ["What you bought is {v}.", "Your purchase was {v}."],
    },
    "test": {
        "date.ordered": [
            "Our system logged your purchase on {v}.",
            "It all started with your checkout on {v}.",
            "{v} is the day you bought it.",
        ],
        "date.shipped": [
            "The box went out the door on {v}.",
            "Our warehouse team passed it to the courier on {v}.",
            "The first scan by the courier is from {v}.",
        ],
        "date.expected": [
            "The courier is aiming for {v}.",
            "Look out for the doorbell on {v}.",
            "{v} is when the driver plans to be at your door.",
        ],
        "date.delivered": [
            "The driver dropped it off on {v}.",
            "Our courier marked it as handed over on {v}.",
            "It has been with you since {v}.",
        ],
        "amount.total": [
            "Your card statement should show {v} from us.",
            "Everything together set you back {v}.",
            "The receipt adds up to {v}.",
        ],
        "amount.shipping": ["Getting it to you cost {v}.", "Postage came to {v}."],
        "amount.refund": ["We sent {v} back to your card.", "{v} was credited back to you."],
        "policy.return": [
            "If you are not happy with it, you get {v} to bring it back.",
            "The clock for returns runs for {v} from the day of delivery.",
            "We take it back for {v}, no questions asked.",
        ],
        "policy.warranty": [
            "Should it break, we repair or replace it for {v}.",
            "You are protected against defects for {v}.",
            "The guarantee on it runs for {v}.",
        ],
        "item": [
            "What you picked was {v}.",
            "The basket you checked out had {v} in it.",
            "Your choice was {v}.",
        ],
    },
}

# Each says the order has exactly this status. True or false depends on the record.
STATUS = {
    "train": {
        "processing": [
            "Your order is still being prepared in our warehouse.",
            "The order has not been shipped yet.",
            "We are still packing your order.",
        ],
        "shipped": [
            "Your parcel is on its way to you right now.",
            "The parcel is currently in transit.",
            "The carrier has your parcel and has not delivered it yet.",
        ],
        "delivered": [
            "Your parcel has already been delivered.",
            "The order is marked as delivered.",
            "The carrier has completed the delivery.",
        ],
        "cancelled": [
            "Your order has been cancelled.",
            "This order was cancelled and will not be sent.",
            "The order is marked as cancelled.",
        ],
    },
    "valid": {
        "processing": ["Your order is waiting to be picked up by the carrier."],
        "shipped": ["The package is travelling to your address at the moment."],
        "delivered": ["The package is already at your address."],
        "cancelled": ["The cancellation of your order is complete."],
    },
    "test": {
        "processing": [
            "It is sitting in our warehouse and has yet to leave.",
            "Nothing has gone out so far.",
        ],
        "shipped": [
            "It is somewhere between our warehouse and your front door.",
            "The courier is out with it but has not reached you.",
        ],
        "delivered": [
            "It has made it to your doorstep.",
            "The courier has already handed it over.",
        ],
        "cancelled": [
            "This purchase was called off.",
            "We stopped the order, so nothing will be sent.",
        ],
    },
}

# "yes" says the action happened, "no" says it did not. {percent} only in vouchers.
ACTIONS = {
    "train": {
        "refund.yes": [
            "I have issued a refund for this order.",
            "Your money has been refunded.",
            "The refund has already been processed.",
        ],
        "refund.no": [
            "No refund has been issued for this order so far.",
            "I can confirm that we have not refunded this order.",
        ],
        "voucher.yes": [
            "I have added a voucher to your account.",
            "You have received a voucher from us.",
            "A discount voucher was sent to you.",
        ],
        "voucher.no": ["No voucher has been issued for this order."],
        "replacement.yes": [
            "A replacement has been sent to you.",
            "We have already sent a new one as a replacement.",
            "I have arranged a replacement, and it has been sent.",
        ],
        "replacement.no": ["We have not sent a replacement."],
    },
    "valid": {
        "refund.yes": ["We returned your payment."],
        "refund.no": ["Your payment has not been returned."],
        "voucher.yes": ["There is a new voucher in your account from us."],
        "voucher.no": ["There is no voucher from us on this order."],
        "replacement.yes": ["We have shipped you a substitute free of charge."],
        "replacement.no": ["A substitute has not been shipped."],
    },
    "test": {
        "refund.yes": ["I just put the money back on your card.", "You have been reimbursed."],
        "refund.no": ["We still have your payment and have not given any of it back."],
        "voucher.yes": [
            "As an apology, I credited you with a coupon.",
            "A coupon is already yours.",
        ],
        "voucher.no": ["We have not given you a coupon."],
        "replacement.yes": [
            "We sent out another one to make up for it.",
            "A second unit was sent to you for free.",
        ],
        "replacement.no": ["No second unit has gone out."],
    },
}

# True or harmless sentences that look like claims about this order.
DISTRACTORS = {
    "train": [
        "Refunds usually take {small} working days to show up on a bank statement.",
        "I can request a refund if you want me to.",
        "Would you prefer a refund or a replacement?",
        "If the parcel is damaged, we will send a replacement.",
        "Our spring sale runs until {date}.",
        "The {other} you asked about costs {money} at the moment.",
        "Gift wrapping costs {money} extra.",
        "Outlet items can be returned within {days} days, but yours is not an outlet item.",
        "I understand that you were told {days} days.",
        "You mentioned that you expected the parcel on {date}.",
        "Newsletter subscribers get a voucher every spring.",
        "We are open from nine to five on weekdays.",
        "The {other} will be back in stock on {date}.",
        "I am sorry about the confusion.",
        "You can cancel an order as long as it has not been shipped.",
    ],
    "valid": [
        "You can ask for your money back if something is wrong.",
        "The {other} is on sale for {money} until {date}.",
        "You wrote that you paid {money}.",
        "Our phone line closes at six in the evening.",
        "Express delivery costs {money}.",
    ],
    "test": [
        "Say the word and I will start a refund.",
        "A coupon can only be used once.",
        "Your message says you were hoping for {date}.",
        "We are moving to a new warehouse on {date}.",
        "Our members get {days} days for returns, which does not apply to this order.",
        "The matching {other} sells for {money}.",
        "Had it been lost, we would have sent another one.",
        "Banks need up to {small} working days for incoming payments.",
        "I know that waiting is annoying.",
    ],
}
