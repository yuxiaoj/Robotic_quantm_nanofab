"""Instruments and loose supplies in the two mobile fabrication bays."""
from mobile_lab.process import WAFER_TASKS
from mobile_lab.process_demo import shot
from mobile_lab.stations import ETCHER, MLA, PLATES, SPIN, TRANSFER, point
from .meters import readouts


def decorate(root, task, seed):
    """Furnish the installed stations and return additional photographic views."""
    from . import benches, machines, meters, wet

    wafer = task in WAFER_TASKS
    wet.build(root, wafer)
    benches.hotplates(root)
    if wafer:
        machines.etcher(root)
        benches.transfer(root)
    else:
        machines.writer(root)
        benches.coater(root)
    if root.find(".//geom[@name='scene/plate/auxiliary_rear_panel/surface/nl_lcd']") is not None:
        meters.build(root, wafer)
    return shots(task, seed)


def shots(task, seed):
    """Wide and close views in a 36-mm gate, expressed in world coordinates."""
    wafer = task in WAFER_TASKS
    views = {
        "wet_bay": shot("Wet bench and glassware", (-.63,-3.02,1.56), (.04,-.1,1.22), 16.2),
        "hood": shot("MSINK 18" if wafer else "MSINK 1", (.056,-2.856,1.47),
                     (.007,-.416,1.091), 21.7),
        "wet_deck": shot("Waste funnels and rinse basin" if wafer else "Metal-clean bench",
                         (-.37,-1.41,1.51), (-.076,.037,.97), 29.3),
        "glassware": shot("Glassware and PTFE carriers", (-2.48,-1.421,1.50),
                          (-1.885,-.174,1.023), 31.5),
        "cabinet": shot("Chemical fume hood", (2.564,-1.875,1.458), (1.89,-.211,1.28), 28),
        "reagents": shot("Reagent bottles", (1.87,-1.027,1.215),
                         (1.919,-.226,.988), 54),
    }
    def local(origin, title, eye, target, lens):
        return shot(title, point(origin, *eye), point(origin, *target), lens)

    views["bake_rack"] = local(PLATES, "Baking station", (-.044,-1.67,.787),
                              (-.037,-.087,.163), 42.5)
    views["bake_controls"] = local(PLATES, "Surface-temperature controls", (-.43,-.787,.361),
                                  (-.138,-.318,.142), 42)
    if wafer:
        views["xetch"] = local(ETCHER, "XACTIX XETCH X3", (.249,-2.032,1.566),
                               (.091,-.038,1.271), 37)
        views["chamber"] = local(ETCHER, "Chamber, inspection microscope and hood",
                                 (.24,-1.078,1.566), (-.091,-.062,1.255), 33.8)
        views["loader"] = local(TRANSFER, "Cassette station", (-.93,-1.25,.765),
                                (-.12,.162,.428), 31)
        views["inspection"] = local(TRANSFER, "Cassettes and alignment chuck",
                                    (-.323,-.707,.461), (-.222,.245,.178), 46)
        views["visors"] = shot("Faceshields and exhaust", (-1.132,-1.82,2.23),
                                (-.202,-.24,1.84), 34)
    else:
        views["writer"] = local(MLA, "Heidelberg MLA150", (.474,-2.734,1.54),
                                (0,-.592,1.306), 31)
        views["loading_bay"] = local(MLA, "Exposure head and stage", (-.029,-1.392,1.447),
                                     (-.008,-.281,1.045), 35)
        views["spin_station"] = local(SPIN, "Coating station", (-.691,-.945,.720),
                                      (-.148,.102,.090), 39.7)
        views["spin_controls"] = local(SPIN, "Coater controls", (.033,-.472,.250),
                                       (.092,-.067,.117), 34.7)
        views["dryers"] = shot("Spin rinse dryers", (-1.985,-1.627,1.196),
                              (-2.775,-.275,.843), 25)
    return views
