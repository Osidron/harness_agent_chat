STYLE='''<style>
.st-key-chat_layout {max-width:900px; margin-inline:auto; padding-bottom:4rem;}
[class*="st-key-chat_row_"] {border-radius:.5rem; padding:0 .15rem;}
[class*="st-key-chat_row_"]:hover {background:#f1f3f5;}
[class*="st-key-chat_row_"][class*="__selected"] {background:#e9edf0;}
[class*="st-key-open_chat_"] button {color:#111;justify-content:flex-start;text-align:left;padding:.35rem .25rem;min-height:2.25rem;}
[class*="st-key-open_chat_"] button p {text-align:left;overflow-wrap:anywhere;}
[class*="st-key-chat_menu_"] button {position:relative;width:2.25rem;min-width:2.25rem;padding:0;min-height:2.25rem;color:#222;}
[class*="st-key-chat_menu_"] button svg,
[class*="st-key-chat_menu_"] button > div > div[aria-hidden="true"] {display:none;}
[class*="st-key-chat_menu_"] button p {display:grid;place-items:center;position:absolute;inset:0;opacity:0;margin:0;font-size:1.4rem;}
[class*="st-key-chat_menu_"] button:hover p,
[class*="st-key-chat_menu_"] button:focus-visible p,
[class*="st-key-chat_menu_"] button[aria-expanded="true"] p {opacity:1;}
[class*="st-key-chat_menu_"] button:hover [data-testid="stIconMaterial"],
[class*="st-key-chat_menu_"] button:focus-visible [data-testid="stIconMaterial"],
[class*="st-key-chat_menu_"] button[aria-expanded="true"] [data-testid="stIconMaterial"] {display:none;}
[data-testid="stPopoverBody"]:has([class*="st-key-chat_actions_"]) {padding:.35rem;min-width:0;width:12rem;}
[class*="st-key-chat_actions_"] {gap:.125rem;}
[class*="st-key-chat_actions_"] button {min-height:2rem;padding:.25rem .65rem;justify-content:flex-start;text-align:left;border-radius:.35rem;}
[class*="st-key-chat_actions_"] button p {font-size:.875rem;line-height:1.4;}
[class*="st-key-message_menu_"] button {color:#687682;min-height:1.75rem;padding:0 .35rem;font-size:1.4rem;}
.source-disclosure {margin:.3rem 0 .8rem;color:#111;}
.source-disclosure summary {list-style:none;cursor:pointer;font-size:1rem;color:#111;display:flex;align-items:center;gap:.45rem;}
.source-disclosure summary::-webkit-details-marker {display:none;}
.source-disclosure summary::before {content:'';display:block;flex:0 0 1rem;width:1rem;height:1rem;background:currentColor;clip-path:polygon(20% 28%,50% 58%,80% 28%,87% 35%,50% 72%,13% 35%);}
.source-disclosure[open] summary::before {transform:rotate(180deg);}
.source-body {margin-left:.5rem;margin-top:.65rem;border-left:2px solid #e1e5e8;padding:.1rem 0 .1rem 1rem;overflow-wrap:anywhere;}
.source-body p {margin:.3rem 0;}
.source-original {white-space:pre-wrap;line-height:1.6;}
.source-id {color:#75818a;font-size:.85rem;}
.source-body table {display:block;max-width:100%;overflow-x:auto;margin-top:.8rem;}
.source-body td,.source-body th {text-align:left;vertical-align:top;padding:.35rem;border-bottom:1px solid #e6eaed;}
.jump-to-input {position:fixed;right:1rem;bottom:1rem;z-index:90;display:flex;align-items:center;justify-content:center;width:2.25rem;height:2.25rem;border-radius:50%;background:white;color:#111!important;border:1px solid #dfe4e8;text-decoration:none!important;box-shadow:0 2px 6px #0001;}
#chat-input {scroll-margin-top:5rem;}
.st-key-composer_tools [data-testid="stPopoverButton"] {border:0;background:transparent;color:#263743;padding:.35rem .65rem;min-height:2rem;}
.st-key-composer_tools [data-testid="stPopoverButton"]:hover {background:#f0f3f5;}
@media(hover:none) {
 [class*="st-key-chat_menu_"] button p {opacity:1;}
 [class*="st-key-chat_menu_"] button [data-testid="stIconMaterial"] {display:none;}
}
@media(max-width:600px) {.st-key-chat_layout {padding-bottom:4rem;}}
</style>'''
