EXTRACT - request payload from source cms (fake news)
- begin individual processing of payload

IDENTIFY - what kind of Arc object will this be, which transformation does it need, generate ANS ID
(depending on identify results) APPEND - extract from supplementary source and append to initial data so complete transformation can occur

INVENTORY - log in db to generate tracking record for future scripts, including hash (possibly better moved after transform)

TRANSFORM - reformat and process source data into ANS, could involve several transformations before final result is achieved

LOAD - send ANS payload to Arc XP via Migration Center API
