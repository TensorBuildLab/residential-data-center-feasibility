"""Study cities: one per major IECC climate zone, taken from the DOE commercial prototype
representative-city set. 'county' = ResStock county EPW used for the data-center model (the county
containing most of the city's dwellings); 'station_zip' = matching TMY3 station archive (design days)."""

CITIES = {
    'miami':       dict(name='Miami, FL',       resstock='FL, Miami',       cz='1A', county='G1200860',
                        station_zip='USA_FL_Miami.Intl.AP.722020_TMY3.zip'),
    'houston':     dict(name='Houston, TX',     resstock='TX, Houston',     cz='2A', county='G4802010',
                        station_zip='USA_TX_Houston-Bush.Intercontinental.AP.722430_TMY3.zip'),
    'phoenix':     dict(name='Phoenix, AZ',     resstock='AZ, Phoenix',     cz='2B', county='G0400130',
                        station_zip='USA_AZ_Phoenix-Sky.Harbor.Intl.AP.722780_TMY3.zip'),
    'atlanta':     dict(name='Atlanta, GA',     resstock='GA, Atlanta',     cz='3A', county='G1301210',
                        station_zip='USA_GA_DeKalb-Peachtree.AP.722196_TMY3.zip'),
    'losangeles':  dict(name='Los Angeles, CA', resstock='CA, Los Angeles', cz='3B', county='G0600370',
                        station_zip='USA_CA_Hawthorne.Muni.AP-Northrop.Field.722956_TMY3.zip'),
    'baltimore':   dict(name='Baltimore, MD',   resstock='MD, Baltimore',   cz='4A', county='G2405100',
                        station_zip='USA_MD_Baltimore-Washington.Intl.Marshall.AP.724060_TMY3.zip'),
    'seattle':     dict(name='Seattle, WA',     resstock='WA, Seattle',     cz='4C', county='G5300330',
                        station_zip='USA_WA_Renton.Muni.AP.727934_TMY3.zip'),
    'chicago':     dict(name='Chicago, IL',     resstock='IL, Chicago',     cz='5A', county='G1700310',
                        station_zip='USA_IL_Chicago.Midway.Intl.AP.725340_TMY3.zip'),
    'denver':      dict(name='Denver, CO',      resstock='CO, Denver',      cz='5B', county='G0800310',
                        station_zip='USA_CO_Aurora-Buckley.AFB.724695_TMY3.zip'),
    'minneapolis': dict(name='Minneapolis, MN', resstock='MN, Minneapolis', cz='6A', county='G2700530',
                        station_zip='USA_MN_Minneapolis-Crystal.AP.726575_TMY3.zip'),
}
