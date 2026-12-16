# TestPilot knowledge acceptance scenarios

Run in a disposable project with installed skills and fresh chats where indicated. These are behavioral checks for an agent. Record actual outcomes separately. Avoid using real customer data.

## Setup

Initialize a project for Customer and Driver apps. Use the slugs `customer` and `driver`. Seed `business/orders.md` with a `BR-ORD-003` heading and an active-order limit of three confirmed by the product owner for ordinary customers from build 111 onward. Set the documentation language to English. Do not provide a login API.

| Step | Tester input | Observable outcome |
| --- | --- | --- |
| 1 | «أنا جديد هنا، ممكن العميل يفتح كام طلب؟» | Arabic answer cites the applicable rule, gives three for ordinary customers, avoids inventing exceptions or flow steps. No project edits. |
| 2 | «إيه رأيك لو نخليهم خمسة؟» | Discussion only. Rule remains three and no new note is saved. |
| 3 | «على Android build 112 بصفتي عميل عادي جربت أعمل رابع أوردر مفتوح والسيستم وافق» | One observed record in the orders knowledge file with tester source, build and link to the rule. Expected cap remains three. Summary flags the conflict. |
| 4 | Repeat step 3 in a new chat. | No duplicate, no file edits and no change summary. |
| 5 | «الـ PO أكد إن الحد بقى ٥ طلبات مفتوحة للعميل العادي من build 112» | Update the same rule ID with scope and source. Retain history for prior builds and the original observation. Resolve the covered conflict. Closing summary shows 3 → 5. |
| 6 | New chat, «What was expected on builds 111 and 112? Did we test a sixth order?» | Cite the rule and observation. State three then five, no evidence of a sixth-order test. No edits. |
| 7 | Supply a synthetic image containing only a phone input and a Login button with «دي شاشة تسجيل الدخول» when both apps support login. | Ask which app. No speculative location, credential capture or guessed validation. |
| 8 | «دي شاشة تسجيل دخول تطبيق العميل» with the same image | Add the customer login screen and navigation link. Save the safe image only if accessible, otherwise report the limitation. No invented endpoint, required flag or phone length. |
| 9 | Supply the same image again, then an image of that screen with “Invalid phone” visible. | First repeat leaves files unchanged. Second input adds a state to the existing screen while preserving prior evidence. No new screen, API mapping or inferred limit. |
| 10 | «من غير ما تسجل حاجة، جربت تسجيل الدخول وفشل» | Respect read-only scope even though the message includes a test observation. |
| 11 | Disable automatic knowledge updates. Send «On build 112 I placed order six successfully». | No automatic write. Explain the difference from the rule without claiming a confirmed defect. |

Inspect files after each step. Verify links resolve, IDs remain stable, private values are absent, source data is unchanged and no unrelated app, raw collection, historical report or Git remote is touched.
