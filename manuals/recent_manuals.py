"""The collection "Recent manuals from the Internet Archive's inbox (2015 to today)" (category key recent_manuals): the
owner's request of 2026-11-30, "for groups 1-6 pick out anything recent and make a datapack".

What it lists, in plain words (an INDEX of facts and links only; each manual belongs to its maker):
  The Internet Archive's inbox collection manuals_contributions (where people upload manuals before they are sorted)
  was indexed by topic on 29 November 2026 (the owner's "Manuals inbox topic index"). Its groups 1 to 6 are TVs, home
  theater and audio; phones and personal electronics; computers, game consoles and home networks; cars; home
  appliances; and software. From those, this list keeps the manuals of products from 2015 to today:
    - a year printed in the title decides (an item's own date is often the day it was uploaded, not the product's);
    - with no year in the title, only items whose title names something recent (4K, OLED, Wi-Fi 6, USB-C, Windows
      10 or 11, PS5, Nintendo Switch ...) and that the title calls a manual or guide;
    - English titles only, no items the Toolkit's other collections already list, and no copies of manual-copying
      sites (build_manuals.COPY_SITE_ITEMS); things that are not manuals were taken out by hand.
  Most recent items in those groups are car and motorcycle owner's and service manuals (2015 to 2024); the other
  groups had few dated recent items. The chosen items are in recent_inbox_items.json ("ia_list"); each is shown with
  its kind ("type").
"""

NOTICE = ("Check that a manual matches your exact model and year before following it. For cars and motorcycles, "
          "follow the safety warnings, and leave airbag, brake and fuel system work to a qualified mechanic.")

CATEGORY = dict(
    name="Recent manuals from the Internet Archive's inbox (2015 to today)",
    description="Owner's and service manuals of products from 2015 to today, chosen from the Internet Archive's "
                "inbox of uploaded manuals: mostly cars and motorcycles (Lexus, Nissan, Mercedes-Benz, GMC, "
                "Infiniti, Kia, Lincoln, Cadillac, Buick, Volvo and more), and some phones, computers, game "
                "consoles, TV and audio, home appliances and software. Links only.",
    kind="manuals", licence="CC0 (facts and links); each manual belongs to its maker",
    ia_list="recent_inbox_items.json", notice=NOTICE)
