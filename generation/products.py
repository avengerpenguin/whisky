import hashlib
import os
import re
import sys
from pathlib import Path
from typing import Literal

import feedparser
from pydantic import BaseModel
from .schema import Source



"""
      <g:product_type></g:product_type>
      <g:product_type>1926</g:product_type>
      <g:product_type>Absinthe  &gt;  France  &gt;  La Fee</g:product_type>
      <g:product_type>Absinthe  &gt;  La Fee</g:product_type>
      <g:product_type>Absinthe</g:product_type>
      <g:product_type>Accessories</g:product_type>
      <g:product_type>Aquavit</g:product_type>
      <g:product_type>Armagnac</g:product_type>
      <g:product_type>Arrack</g:product_type>
      <g:product_type>Baijiu</g:product_type>
      <g:product_type>Barware</g:product_type>
      <g:product_type>Beer  &gt;  England  &gt;  Pistonhead</g:product_type>
      <g:product_type>Beer  &gt;  Scotland</g:product_type>
      <g:product_type>Beer  &gt;  Sweden  &gt;  Pistonhead</g:product_type>
      <g:product_type>Bitters  &gt;  Italy  &gt;  Martini</g:product_type>
      <g:product_type>Bitters  &gt;  Italy</g:product_type>
      <g:product_type>Bitters</g:product_type>
      <g:product_type>Bonzer</g:product_type>
      <g:product_type>Books</g:product_type>
      <g:product_type>Bottled Cocktails</g:product_type>
      <g:product_type>Boxes</g:product_type>
      <g:product_type>Brandy  &gt;  Australia</g:product_type>
      <g:product_type>Brandy  &gt;  Cognac  &gt;  Courvoisier</g:product_type>
      <g:product_type>Brandy  &gt;  Cognac  &gt;  France  &gt;  Courvoisier</g:product_type>
      <g:product_type>Brandy  &gt;  Cognac  &gt;  France  &gt;  Hennessy</g:product_type>
      <g:product_type>Brandy  &gt;  Cognac  &gt;  France  &gt;  Hine</g:product_type>
      <g:product_type>Brandy  &gt;  Cognac  &gt;  France  &gt;  Remy Martin</g:product_type>
      <g:product_type>Brandy  &gt;  Cognac  &gt;  France  &gt;  The Last Drop Distillers</g:product_type>
      <g:product_type>Brandy  &gt;  Cognac  &gt;  France</g:product_type>
      <g:product_type>Brandy  &gt;  Cognac  &gt;  Louis Royer</g:product_type>
      <g:product_type>Brandy  &gt;  Cognac  &gt;  Martell</g:product_type>
      <g:product_type>Brandy  &gt;  France</g:product_type>
      <g:product_type>Brandy  &gt;  India  &gt;  Paul John</g:product_type>
      <g:product_type>Brandy  &gt;  Spain</g:product_type>
      <g:product_type>Brandy</g:product_type>
      <g:product_type>Cachaca</g:product_type>
      <g:product_type>Calvados</g:product_type>
      <g:product_type>Campbeltown</g:product_type>
      <g:product_type>Celebrity Spirits</g:product_type>
      <g:product_type>Champagne  &gt;  France</g:product_type>
      <g:product_type>Champagne &amp; Wine</g:product_type>
      <g:product_type>Champagne</g:product_type>
      <g:product_type>Cider</g:product_type>
      <g:product_type>Cigars</g:product_type>
      <g:product_type>Cognac  &gt;  France  &gt;  Courvoisier</g:product_type>
      <g:product_type>Cognac  &gt;  France  &gt;  Hennessy</g:product_type>
      <g:product_type>Cognac / Brandy</g:product_type>
      <g:product_type>Cognac</g:product_type>
      <g:product_type>Concentrate</g:product_type>
      <g:product_type>Drinks by the Dram</g:product_type>
      <g:product_type>Eaux de Vie</g:product_type>
      <g:product_type>eteaket</g:product_type>
      <g:product_type>Exclusives</g:product_type>
      <g:product_type>Feature  &gt;  Formula 1 Spirits</g:product_type>
      <g:product_type>Feature  &gt;  St. Patrick&apos;s Day</g:product_type>
      <g:product_type>Food</g:product_type>
      <g:product_type>Fortified Wine  &gt;  England  &gt;  Lindisfarne</g:product_type>
      <g:product_type>Fortified Wine  &gt;  Port  &gt;  Taylor&apos;s</g:product_type>
      <g:product_type>Fortified Wine  &gt;  Port</g:product_type>
      <g:product_type>Fortified Wine  &gt;  Sherry  &gt;  Spain</g:product_type>
      <g:product_type>Fortified Wine  &gt;  Vermouth  &gt;  France</g:product_type>
      <g:product_type>Fortified Wine  &gt;  Vermouth  &gt;  Italy  &gt;  Martini</g:product_type>
      <g:product_type>Fortified Wine  &gt;  Vermouth  &gt;  Italy</g:product_type>
      <g:product_type>Fortified Wine  &gt;  Vermouth  &gt;  Rest of the World</g:product_type>
      <g:product_type>Fortified Wine  &gt;  Vermouth</g:product_type>
      <g:product_type>France</g:product_type>
      <g:product_type>Fruit Brandy</g:product_type>
      <g:product_type>Fruit Purees</g:product_type>
      <g:product_type>Fruit Wine</g:product_type>
      <g:product_type>Fudge</g:product_type>
      <g:product_type>Gift Ideas  &gt;  10 Year Old Spirits</g:product_type>
      <g:product_type>Gift Ideas  &gt;  18 Year Old Spirits</g:product_type>
      <g:product_type>Gift Ideas  &gt;  25 Year Old Spirits</g:product_type>
      <g:product_type>Gift Ideas  &gt;  30 Year Old Spirits</g:product_type>
      <g:product_type>Gift Ideas  &gt;  Corporate Gifts</g:product_type>
      <g:product_type>Gift Ideas  &gt;  Gifts under £100</g:product_type>
      <g:product_type>Gift Ideas  &gt;  Gifts under £20</g:product_type>
      <g:product_type>Gift Ideas  &gt;  Gifts under £50</g:product_type>
      <g:product_type>Gift Ideas  &gt;  Glass Packs</g:product_type>
      <g:product_type>Gift Ideas  &gt;  Halloween Gift Ideas</g:product_type>
      <g:product_type>Gift Ideas  &gt;  Luxury Gifts</g:product_type>
      <g:product_type>Gift Ideas  &gt;  Mother&apos;s Day Gift Ideas</g:product_type>
      <g:product_type>Gift Ideas</g:product_type>
      <g:product_type>Gin  &gt;  Australia</g:product_type>
      <g:product_type>Gin  &gt;  Botanist</g:product_type>
      <g:product_type>Gin  &gt;  Caorunn</g:product_type>
      <g:product_type>Gin  &gt;  Cotswolds</g:product_type>
      <g:product_type>Gin  &gt;  Drinks by the Dram</g:product_type>
      <g:product_type>Gin  &gt;  Eden Mill</g:product_type>
      <g:product_type>Gin  &gt;  Edinburgh Gin</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Berry Bros. &amp; Rudd</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Cambridge</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Darnley&apos;s Gin</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Edinburgh Gin</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Fallen Angel</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Ford&apos;s</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Fordington</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Gordon&apos;s</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Jaffa Cake</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Mermaid</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Plymouth</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Poetic License</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Silent Pool</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Tanqueray</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  That Boutique-y Gin Company</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  The Lakes Distillery</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Twisted Nose</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Warner&apos;s</g:product_type>
      <g:product_type>Gin  &gt;  England  &gt;  Wildcat</g:product_type>
      <g:product_type>Gin  &gt;  England</g:product_type>
      <g:product_type>Gin  &gt;  Finland  &gt;  Kyro</g:product_type>
      <g:product_type>Gin  &gt;  France  &gt;  Citadelle</g:product_type>
      <g:product_type>Gin  &gt;  France  &gt;  Nouaison</g:product_type>
      <g:product_type>Gin  &gt;  Hendrick&apos;s</g:product_type>
      <g:product_type>Gin  &gt;  House of Suntory</g:product_type>
      <g:product_type>Gin  &gt;  Ireland  &gt;  Dingle</g:product_type>
      <g:product_type>Gin  &gt;  Ireland</g:product_type>
      <g:product_type>Gin  &gt;  Island  &gt;  Isle of Harris</g:product_type>
      <g:product_type>Gin  &gt;  Island  &gt;  Tobermory</g:product_type>
      <g:product_type>Gin  &gt;  Islay</g:product_type>
      <g:product_type>Gin  &gt;  Italy</g:product_type>
      <g:product_type>Gin  &gt;  Japan  &gt;  House of Suntory</g:product_type>
      <g:product_type>Gin  &gt;  Japan  &gt;  Nikka</g:product_type>
      <g:product_type>Gin  &gt;  Japan  &gt;  ROKU</g:product_type>
      <g:product_type>Gin  &gt;  Japan</g:product_type>
      <g:product_type>Gin  &gt;  Liqueur  &gt;  England  &gt;  Imaginaria</g:product_type>
      <g:product_type>Gin  &gt;  Liqueur  &gt;  England  &gt;  Poetic License</g:product_type>
      <g:product_type>Gin  &gt;  Liqueur  &gt;  England</g:product_type>
      <g:product_type>Gin  &gt;  Liqueur</g:product_type>
      <g:product_type>Gin  &gt;  Makar</g:product_type>
      <g:product_type>Gin  &gt;  Monkey 47</g:product_type>
      <g:product_type>Gin  &gt;  Pink Gin  &gt;  England  &gt;  Gordon&apos;s</g:product_type>
      <g:product_type>Gin  &gt;  Pink Gin  &gt;  England  &gt;  Imaginaria</g:product_type>
      <g:product_type>Gin  &gt;  Pink Gin  &gt;  England  &gt;  Mermaid</g:product_type>
      <g:product_type>Gin  &gt;  Pink Gin  &gt;  England  &gt;  Poetic License</g:product_type>
      <g:product_type>Gin  &gt;  Pink Gin  &gt;  England  &gt;  Warner&apos;s</g:product_type>
      <g:product_type>Gin  &gt;  Pink Gin  &gt;  Finland  &gt;  Kyro</g:product_type>
      <g:product_type>Gin  &gt;  Pink Gin  &gt;  Scotland  &gt;  Loch Lomond</g:product_type>
      <g:product_type>Gin  &gt;  Pink Gin  &gt;  Warner&apos;s</g:product_type>
      <g:product_type>Gin  &gt;  Pink Gin</g:product_type>
      <g:product_type>Gin  &gt;  Rest of the World</g:product_type>
      <g:product_type>Gin  &gt;  Rock Rose</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Barra</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Botanist</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Caorunn</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Darnley&apos;s Gin</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Eden Mill</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Edinburgh Gin</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Glaswegin</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Hendrick&apos;s</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Loch Lomond</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Secret Garden</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Tanqueray</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Tobermory</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  Verano</g:product_type>
      <g:product_type>Gin  &gt;  Scotland  &gt;  William Foulds and Co</g:product_type>
      <g:product_type>Gin  &gt;  Scotland</g:product_type>
      <g:product_type>Gin  &gt;  Sloe Gin  &gt;  England  &gt;  Gordon&apos;s</g:product_type>
      <g:product_type>Gin  &gt;  Sloe Gin  &gt;  England  &gt;  Plymouth</g:product_type>
      <g:product_type>Gin  &gt;  Spain</g:product_type>
      <g:product_type>Gin  &gt;  Speyside  &gt;  Caorunn</g:product_type>
      <g:product_type>Gin  &gt;  That Boutique-y Gin Company</g:product_type>
      <g:product_type>Gin  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Gin  &gt;  USA  &gt;  Aviation</g:product_type>
      <g:product_type>Gin  &gt;  USA</g:product_type>
      <g:product_type>Gin  &gt;  Warner&apos;s</g:product_type>
      <g:product_type>Gin</g:product_type>
      <g:product_type>Glassware</g:product_type>
      <g:product_type>Glencairn</g:product_type>
      <g:product_type>Grappa</g:product_type>
      <g:product_type>Highland  &gt;  eteaket</g:product_type>
      <g:product_type>Highland</g:product_type>
      <g:product_type>Independent Bottlers  &gt;  The Single Cask</g:product_type>
      <g:product_type>Independent Bottlers  &gt;  Whisky Craft</g:product_type>
      <g:product_type>Ireland  &gt;  Drinks by the Dram</g:product_type>
      <g:product_type>Islay</g:product_type>
      <g:product_type>Jenever</g:product_type>
      <g:product_type>Limited Editions</g:product_type>
      <g:product_type>Liqueur  &gt;  Campbeltown</g:product_type>
      <g:product_type>Liqueur  &gt;  Finland  &gt;  Kyro</g:product_type>
      <g:product_type>Liqueur  &gt;  France  &gt;  Cointreau</g:product_type>
      <g:product_type>Liqueur  &gt;  Mexico</g:product_type>
      <g:product_type>Liqueur  &gt;  Scotland</g:product_type>
      <g:product_type>Liqueur</g:product_type>
      <g:product_type>Liqueurs</g:product_type>
      <g:product_type>Lowland</g:product_type>
      <g:product_type>Madeira</g:product_type>
      <g:product_type>Mead</g:product_type>
      <g:product_type>Mezcal  &gt;  Liqueur  &gt;  Mexico  &gt;  Cazcabel</g:product_type>
      <g:product_type>Mezcal  &gt;  Mexico  &gt;  Drinks by the Dram</g:product_type>
      <g:product_type>Mezcal  &gt;  Mexico</g:product_type>
      <g:product_type>Mezcal  &gt;  Rest of the World  &gt;  Del Maguey</g:product_type>
      <g:product_type>Mezcal  &gt;  Rest of the World  &gt;  Jose Cuervo</g:product_type>
      <g:product_type>Mezcal  &gt;  Tequila  &gt;  Mexico  &gt;  1800</g:product_type>
      <g:product_type>Mezcal  &gt;  Tequila  &gt;  Mexico  &gt;  Don Julio</g:product_type>
      <g:product_type>Mezcal  &gt;  Tequila  &gt;  Mexico  &gt;  Jose Cuervo</g:product_type>
      <g:product_type>Mezcal  &gt;  Tequila  &gt;  Mexico  &gt;  Patron</g:product_type>
      <g:product_type>Mezcal  &gt;  Tequila  &gt;  Mexico</g:product_type>
      <g:product_type>Mezcal  &gt;  Tequila  &gt;  Patron</g:product_type>
      <g:product_type>Mezcal  &gt;  Tequila  &gt;  Rest of the World  &gt;  1800</g:product_type>
      <g:product_type>Mezcal  &gt;  Tequila  &gt;  Rest of the World  &gt;  Jose Cuervo</g:product_type>
      <g:product_type>Mezcal  &gt;  Tequila  &gt;  Rest of the World</g:product_type>
      <g:product_type>Mezcal  &gt;  Tequila</g:product_type>
      <g:product_type>Mezcal</g:product_type>
      <g:product_type>Miniatures  &gt;  Whisky Miniatures  &gt;  Scotch Whisky Miniatures</g:product_type>
      <g:product_type>Miniatures  &gt;  Whisky Miniatures  &gt;  World Whisky Miniatures</g:product_type>
      <g:product_type>Mixed Drinks  &gt;  England  &gt;  Fallen Angel</g:product_type>
      <g:product_type>Mixed Drinks  &gt;  England  &gt;  Jaffa Cake</g:product_type>
      <g:product_type>Mixed Drinks  &gt;  England  &gt;  Mermaid</g:product_type>
      <g:product_type>Mixed Drinks  &gt;  Rest of the World  &gt;  Jose Cuervo</g:product_type>
      <g:product_type>Mixed Drinks  &gt;  Reyka</g:product_type>
      <g:product_type>Mixed Drinks  &gt;  Scotland  &gt;  Hendrick&apos;s</g:product_type>
      <g:product_type>Mixed Drinks  &gt;  Scotland  &gt;  Monkey Shoulder</g:product_type>
      <g:product_type>Mixed Drinks  &gt;  Speyside  &gt;  Glenfiddich</g:product_type>
      <g:product_type>Mixed Drinks</g:product_type>
      <g:product_type>Mixers</g:product_type>
      <g:product_type>Moonshine</g:product_type>
      <g:product_type>New Arrivals  &gt;  New Whisky</g:product_type>
      <g:product_type>New Arrivals</g:product_type>
      <g:product_type>New Make Spirit  &gt;  Scotland  &gt;  Holyrood</g:product_type>
      <g:product_type>New Make Spirit  &gt;  Scotland</g:product_type>
      <g:product_type>New Make Spirit  &gt;  Single Malt  &gt;  Australia</g:product_type>
      <g:product_type>New Make Spirit  &gt;  USA  &gt;  Buffalo Trace</g:product_type>
      <g:product_type>No Alcohol  &gt;  Italy</g:product_type>
      <g:product_type>No Alcohol</g:product_type>
      <g:product_type>Noble Isle</g:product_type>
      <g:product_type>Oak &amp; Ember</g:product_type>
      <g:product_type>Old &amp; Rare  &gt;  21 Year Old Spirits</g:product_type>
      <g:product_type>Old &amp; Rare  &gt;  30 - 40 Year Old Spirits</g:product_type>
      <g:product_type>Old &amp; Rare</g:product_type>
      <g:product_type>Other fortified</g:product_type>
      <g:product_type>Ovenbird Coffee Roasters Co.</g:product_type>
      <g:product_type>Parker&apos;s Heritage</g:product_type>
      <g:product_type>Pisco</g:product_type>
      <g:product_type>Poitin</g:product_type>
      <g:product_type>Port</g:product_type>
      <g:product_type>Purees</g:product_type>
      <g:product_type>Ready To Drink  &gt;  Cocktail Bundles</g:product_type>
      <g:product_type>Rest of the World</g:product_type>
      <g:product_type>Rum  &gt;  Australia</g:product_type>
      <g:product_type>Rum  &gt;  Barbados  &gt;  Foursquare</g:product_type>
      <g:product_type>Rum  &gt;  Barbados  &gt;  Kill Devil</g:product_type>
      <g:product_type>Rum  &gt;  Barbados  &gt;  Mount Gay</g:product_type>
      <g:product_type>Rum  &gt;  Barbados  &gt;  Plantation</g:product_type>
      <g:product_type>Rum  &gt;  Barbados  &gt;  The Kraken</g:product_type>
      <g:product_type>Rum  &gt;  Barbados</g:product_type>
      <g:product_type>Rum  &gt;  Blend  &gt;  Barbados  &gt;  Mount Gay</g:product_type>
      <g:product_type>Rum  &gt;  Blend  &gt;  Rest of the World</g:product_type>
      <g:product_type>Rum  &gt;  Caroni</g:product_type>
      <g:product_type>Rum  &gt;  Dominican Republic  &gt;  Brugal</g:product_type>
      <g:product_type>Rum  &gt;  Drinks by the Dram</g:product_type>
      <g:product_type>Rum  &gt;  Eminente</g:product_type>
      <g:product_type>Rum  &gt;  England  &gt;  Dead Man&apos;s Fingers</g:product_type>
      <g:product_type>Rum  &gt;  England  &gt;  Fallen Angel</g:product_type>
      <g:product_type>Rum  &gt;  England  &gt;  Jaffa Cake</g:product_type>
      <g:product_type>Rum  &gt;  England  &gt;  Pusser&apos;s</g:product_type>
      <g:product_type>Rum  &gt;  England</g:product_type>
      <g:product_type>Rum  &gt;  Fiji</g:product_type>
      <g:product_type>Rum  &gt;  Glenkeir Treasures</g:product_type>
      <g:product_type>Rum  &gt;  Guyana</g:product_type>
      <g:product_type>Rum  &gt;  Havana Club</g:product_type>
      <g:product_type>Rum  &gt;  Island  &gt;  Barra</g:product_type>
      <g:product_type>Rum  &gt;  Jamaica  &gt;  Cut</g:product_type>
      <g:product_type>Rum  &gt;  Jamaica  &gt;  Hampden Estate</g:product_type>
      <g:product_type>Rum  &gt;  Jamaica  &gt;  Worthy Park</g:product_type>
      <g:product_type>Rum  &gt;  Jamaica</g:product_type>
      <g:product_type>Rum  &gt;  Kill Devil</g:product_type>
      <g:product_type>Rum  &gt;  Liqueur  &gt;  England  &gt;  Fallen Angel</g:product_type>
      <g:product_type>Rum  &gt;  Malibu</g:product_type>
      <g:product_type>Rum  &gt;  Mauritius</g:product_type>
      <g:product_type>Rum  &gt;  Mermaid</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Angostura</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Brugal</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Caroni</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Diplomatico</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Eminente</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Equiano</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Flor de Cana</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Jung &amp; Wulff</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Kill Devil</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Matusalem</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Phraya</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Plantation</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  The Kraken</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World  &gt;  Zacapa</g:product_type>
      <g:product_type>Rum  &gt;  Rest of the World</g:product_type>
      <g:product_type>Rum  &gt;  Sailor Jerry</g:product_type>
      <g:product_type>Rum  &gt;  Scotland  &gt;  Glasgow Distillery Co.</g:product_type>
      <g:product_type>Rum  &gt;  Scotland  &gt;  Wester</g:product_type>
      <g:product_type>Rum  &gt;  Scotland</g:product_type>
      <g:product_type>Rum  &gt;  Single Malt  &gt;  Barbados  &gt;  Plantation</g:product_type>
      <g:product_type>Rum  &gt;  The Netherlands</g:product_type>
      <g:product_type>Rum</g:product_type>
      <g:product_type>Sake</g:product_type>
      <g:product_type>Schnapps</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Ballantine&apos;s</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Bell&apos;s</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Black Bottle</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Campbeltown</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Dewar&apos;s</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Highland  &gt;  Dewar&apos;s</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Highland  &gt;  Loch Lomond</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Island</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Islay</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Johnnie Walker</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Lowland  &gt;  Inchdairnie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Antiquary</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Ballantine&apos;s</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Bell&apos;s</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Black Bottle</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Black Bull</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Blue Hanger</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Chivas Regal</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Compass Box</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Famous Grouse</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  House Of Hazelwood</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Johnnie Walker</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Monkey Shoulder</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Robert Burns</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Scottish Leader</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Stylish Whiskies</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  The Last Drop Distillers</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Whisky Works</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  White Heather</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Whyte and Mackay</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland  &gt;  Wildmoor</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Scotland</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Speyside  &gt;  Chivas Regal</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Speyside  &gt;  Royal Salute</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  Spirit of Freedom</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  The Last Drop Distillers</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend  &gt;  The Tweeddale</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blend</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Ballantine&apos;s</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Campbeltown</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Chivas Regal</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Compass Box</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Highland  &gt;  Highland Journey</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Highland  &gt;  Stylish Whiskies</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Highland  &gt;  Teacher&apos;s</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Highland  &gt;  Whisky Works</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Highland</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Island</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Islay  &gt;  Big Peat</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Islay  &gt;  Elements of Islay</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Islay  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Islay  &gt;  Wemyss Malts</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Islay</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Johnnie Walker</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Lowland</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Monkey Shoulder</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland  &gt;  Ballantine&apos;s</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland  &gt;  Blairmhor</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland  &gt;  Chivas Regal</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland  &gt;  Coimeasgadh</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland  &gt;  Compass Box</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland  &gt;  Famous Grouse</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland  &gt;  House Of Hazelwood</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland  &gt;  Johnnie Walker</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland  &gt;  The Lost Distillery Co.</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland  &gt;  Wemyss Malts</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Scotland</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Shackleton</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  Speyside</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt  &gt;  The Lost Distillery Co.</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Malt</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Blended Whisky</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Cask Strength Whisky</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Flora &amp; Fauna</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Game Of Thrones</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Glenkeir Treasures</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Carsebridge</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Girvan</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Haig Club</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Highland  &gt;  Arbikie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Highland  &gt;  Invergordon</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Highland  &gt;  Loch Lomond</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Highland  &gt;  North British</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Highland  &gt;  Teaninich</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Invergordon</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Lowland  &gt;  Cambus</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Lowland  &gt;  Cameronbridge</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Lowland  &gt;  Inchdairnie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Lowland  &gt;  North British</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Lowland  &gt;  Strathclyde</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Lowland  &gt;  Whisky Works</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Scotland  &gt;  Cambus</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Scotland  &gt;  Compass Box</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Scotland  &gt;  House Of Hazelwood</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Scotland  &gt;  The Tweeddale</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain  &gt;  Scotland</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain Whisky</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Grain</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Islay  &gt;  Caol Ila</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Liqueur  &gt;  Arran</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Liqueur  &gt;  Bruadar</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Liqueur  &gt;  Drambuie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Liqueur  &gt;  Glayva</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Liqueur  &gt;  Highland</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Liqueur  &gt;  Old Pulteney</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Liqueur  &gt;  Scotland  &gt;  Stag&apos;s Breath</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Liqueur  &gt;  Scotland  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Liqueur  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Macbeth</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Rye  &gt;  USA  &gt;  Michter&apos;s</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotch Whisky Regions  &gt;  Highlands</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotch Whisky Regions  &gt;  Islands</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotch Whisky Regions  &gt;  Islay</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotch Whisky Regions  &gt;  Lowlands</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotch Whisky Regions  &gt;  Speyside</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotland  &gt;  Compass Box</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotland  &gt;  Drinks by the Dram</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotland  &gt;  Glenkeir Treasures</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotland  &gt;  House Of Hazelwood</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotland  &gt;  Johnnie Walker</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotland  &gt;  William Foulds and Co</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Scotland</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Angostura</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Campbeltown  &gt;  Glen Scotia</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Campbeltown  &gt;  Kilkerran</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Campbeltown  &gt;  Longrow</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Campbeltown  &gt;  Springbank</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Caol Ila</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  England  &gt;  The Lakes Distillery</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Glen Grant</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  GlenAllachie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Aberfeldy</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  anCnoc</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Ardgowan</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Ardmore</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Ardnamurchan</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Balblair</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Ballechin</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Ben Nevis</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Blair Athol</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Brora</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Clynelish</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Compass Box</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Dallas Dhu</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Dalmunach</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Dalwhinnie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Deanston</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Dewar&apos;s</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Edradour</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Fettercairn</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Glen Garioch</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Glen Mhor</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Glen Ord</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Glencadam</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Glenesk</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Glenfiddich</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Glenglassaugh</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Glengoyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Glenlochy</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Glenmorangie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Glenturret</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Highland Park</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Inchmurrin</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Invergordon</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Ledaig</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Loch Lomond</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Lochside</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Macduff</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Nc&apos;nean</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  North Point</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Oban</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Old Pulteney</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  River Rock</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Royal Brackla</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Royal Lochnagar</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Stylish Whiskies</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Teaninich</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  The Dalmore</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  The GlenDronach</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  The Glenlivet</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  The Macallan</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Tomatin</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Tullibardine</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland  &gt;  Wolfburn</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland Park</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Highland</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  India  &gt;  Paul John</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  The Irishman</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Arran</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Highland Park</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Isle of Harris</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Isle of Raasay</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Jura</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Lagg</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Ledaig</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Scapa</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Talisker</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Tobermory</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Torabhaig</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Island</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Aerolite</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Ardbeg</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Ardnahoe</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Bowmore</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Bruichladdich</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Bunnahabhain</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Caol Ila</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Character of Islay</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Glenkeir Treasures</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Highland Park</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Jura</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Kilchoman</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Lagavulin</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Laphroaig</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Octomore</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Port Askaig</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Port Charlotte</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Port Ellen</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Scarabus</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Islay</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Hatozaki</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Japan</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lagg</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Ailsa Bay</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Auchentoshan</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Bladnoch</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Daftmill</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Glasgow Distillery Co.</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Glenkinchie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Inchdairnie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Kinclaith</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  King&apos;s Inch</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Kingsbarns</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Lindores Abbey</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Littlemill</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Lochlea</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  North British</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Rosebank</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  St Magdalene</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Stylish Whiskies</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  The Clydeside Distillery</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland  &gt;  Tobermory</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Lowland</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Mortlach</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Octomore</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Scotland  &gt;  Glenrothes</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Scotland  &gt;  Johnnie Walker</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Scotland  &gt;  Jura</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Scotland  &gt;  Laphroaig</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Scotland  &gt;  Ledaig</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Scotland  &gt;  Lindores Abbey</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Scotland  &gt;  Loch Lomond</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Scotland  &gt;  Scapa</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Scotland  &gt;  William Foulds and Co</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Scotland</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Aberlour</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Allt a&apos;Bhainne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  anCnoc</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Auchroisk</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Aultmore</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Balmenach</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Banff</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Benriach</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Benrinnes</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Benromach</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Braes of Glenlivet</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Braeval</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Caperdonich</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Cardhu</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Compass Box</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Convalmore</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Cragganmore</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Craigellachie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Dailuaine</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Dalmunach</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glen Elgin</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glen Grant</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glen Keith</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glen Mhor</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glen Moray</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glen Ord</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glen Spey</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  GlenAllachie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glenburgie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glendullan</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glenfarclas</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glenfiddich</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glenglassaugh</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glenkeir Treasures</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glenlossie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glenrothes</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Glentauchers</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Imperial</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Inchgower</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Knockando</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Knockdhu</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Linkwood</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Longmorn</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Macduff</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Mannochmore</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Miltonduff</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Monkey Shoulder</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Mortlach</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Mosstowie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Pittyvaich</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Roseisle</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Spey</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Speyburn</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Strathisla</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Strathmill</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Tamdhu</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Tamnavulin</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  The Balvenie</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  The GlenDronach</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  The Glenlivet</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  The Macallan</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  The Singleton of Dufftown</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Tomintoul</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside  &gt;  Tormore</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Speyside</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  The Macallan</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt  &gt;  Whisky Works</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt Whisky</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Single Malt</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Speyside  &gt;  Glen Elgin</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  Speyside  &gt;  Mannochmore</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotch Whisky  &gt;  William Grants</g:product_type>
      <g:product_type>Scotch Whisky</g:product_type>
      <g:product_type>Scotland  &gt;  The Loch Fyne</g:product_type>
      <g:product_type>Scotland</g:product_type>
      <g:product_type>Sherry</g:product_type>
      <g:product_type>Shochu</g:product_type>
      <g:product_type>Sotol</g:product_type>
      <g:product_type>Sparkling Wine  &gt;  Champagne  &gt;  France  &gt;  Moet Chandon</g:product_type>
      <g:product_type>Sparkling Wine  &gt;  Champagne  &gt;  France  &gt;  Perrier Jouet</g:product_type>
      <g:product_type>Sparkling Wine  &gt;  Champagne  &gt;  France</g:product_type>
      <g:product_type>Sparkling Wine  &gt;  Cognac  &gt;  France  &gt;  Remy Martin</g:product_type>
      <g:product_type>Sparkling Wine</g:product_type>
      <g:product_type>Special Offers</g:product_type>
      <g:product_type>Speyside  &gt;  Glenfiddich</g:product_type>
      <g:product_type>Speyside</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Armagnac  &gt;  France</g:product_type>
      <g:product_type>Spirit Drink  &gt;  England  &gt;  Keepr&apos;s</g:product_type>
      <g:product_type>Spirit Drink  &gt;  England</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Highland  &gt;  Nc&apos;nean</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Ireland</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Japan</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Liqueur  &gt;  Australia  &gt;  Mr Black</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Liqueur  &gt;  France</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Liqueur  &gt;  Italy  &gt;  Disaronno</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Liqueur  &gt;  Italy</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Liqueur  &gt;  Jagermeister</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Liqueur  &gt;  Midori</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Liqueur  &gt;  Rest of the World  &gt;  Berry Bros. &amp; Rudd</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Liqueur  &gt;  Rest of the World  &gt;  Tia Maria</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Liqueur  &gt;  Rest of the World</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Liqueur  &gt;  USA</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Liqueur</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Low Alcohol  &gt;  Atopia</g:product_type>
      <g:product_type>Spirit Drink  &gt;  No Alcohol  &gt;  England  &gt;  Tanqueray</g:product_type>
      <g:product_type>Spirit Drink  &gt;  No Alcohol  &gt;  Lyre&apos;s</g:product_type>
      <g:product_type>Spirit Drink  &gt;  No Alcohol  &gt;  Scotland</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Rest of the World  &gt;  Angostura</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Rest of the World</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Rye  &gt;  USA  &gt;  Widow Jane</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Rye  &gt;  USA</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Scotland  &gt;  Lindores Abbey</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Single Malt  &gt;  England</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Tequila  &gt;  Mexico</g:product_type>
      <g:product_type>Spirit Drink  &gt;  USA</g:product_type>
      <g:product_type>Spirit Drink  &gt;  Vermouth  &gt;  Spain</g:product_type>
      <g:product_type>Spirit Drink</g:product_type>
      <g:product_type>Spirit</g:product_type>
      <g:product_type>Spirits &amp; Liqueurs</g:product_type>
      <g:product_type>Stylish Whiskies</g:product_type>
      <g:product_type>Syrup</g:product_type>
      <g:product_type>Syrups and Cordials</g:product_type>
      <g:product_type>Tasting Set</g:product_type>
      <g:product_type>Tequila  &gt;  Mexico  &gt;  Don Julio</g:product_type>
      <g:product_type>Tequila  &gt;  Mexico</g:product_type>
      <g:product_type>Tequila</g:product_type>
      <g:product_type>The Loch Fyne</g:product_type>
      <g:product_type>Vermouth</g:product_type>
      <g:product_type>Vodka  &gt;  Au Vodka</g:product_type>
      <g:product_type>Vodka  &gt;  Canada  &gt;  Crystal Head</g:product_type>
      <g:product_type>Vodka  &gt;  England  &gt;  Au Vodka</g:product_type>
      <g:product_type>Vodka  &gt;  England  &gt;  Keepr&apos;s</g:product_type>
      <g:product_type>Vodka  &gt;  England  &gt;  Mermaid</g:product_type>
      <g:product_type>Vodka  &gt;  Finland</g:product_type>
      <g:product_type>Vodka  &gt;  France  &gt;  Ciroc</g:product_type>
      <g:product_type>Vodka  &gt;  France  &gt;  Grey Goose</g:product_type>
      <g:product_type>Vodka  &gt;  Island  &gt;  Barra</g:product_type>
      <g:product_type>Vodka  &gt;  Japan  &gt;  House of Suntory</g:product_type>
      <g:product_type>Vodka  &gt;  Liqueur  &gt;  England  &gt;  Keepr&apos;s</g:product_type>
      <g:product_type>Vodka  &gt;  Liqueur  &gt;  Scotland</g:product_type>
      <g:product_type>Vodka  &gt;  Liqueur</g:product_type>
      <g:product_type>Vodka  &gt;  Poland</g:product_type>
      <g:product_type>Vodka  &gt;  Rest of the World  &gt;  Effen</g:product_type>
      <g:product_type>Vodka  &gt;  Rest of the World  &gt;  Elijah Craig</g:product_type>
      <g:product_type>Vodka  &gt;  Rest of the World  &gt;  Ketel One</g:product_type>
      <g:product_type>Vodka  &gt;  Rest of the World</g:product_type>
      <g:product_type>Vodka  &gt;  Russia  &gt;  Beluga</g:product_type>
      <g:product_type>Vodka  &gt;  Scotland</g:product_type>
      <g:product_type>Vodka  &gt;  Single Malt  &gt;  Au Vodka</g:product_type>
      <g:product_type>Vodka  &gt;  Ukraine  &gt;  Nemiroff</g:product_type>
      <g:product_type>Vodka  &gt;  USA  &gt;  Buffalo Trace</g:product_type>
      <g:product_type>Vodka  &gt;  Wales</g:product_type>
      <g:product_type>Vodka</g:product_type>
      <g:product_type>Whiskies</g:product_type>
      <g:product_type>Whisky Books</g:product_type>
      <g:product_type>William Foulds and Co</g:product_type>
      <g:product_type>Wine  &gt;  Dessert Wine</g:product_type>
      <g:product_type>Wine  &gt;  Fortified Wine</g:product_type>
      <g:product_type>Wine  &gt;  Liqueur  &gt;  Italy</g:product_type>
      <g:product_type>Wine  &gt;  Red Wine</g:product_type>
      <g:product_type>Wine  &gt;  Vermouth  &gt;  Italy</g:product_type>
      <g:product_type>Wine</g:product_type>
      <g:product_type>World Whisky  &gt;  American Whiskey  &gt;  Bourbon Whiskey</g:product_type>
      <g:product_type>World Whisky  &gt;  American Whiskey  &gt;  Jack Daniel&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  American Whiskey  &gt;  Kentucky Whiskey</g:product_type>
      <g:product_type>World Whisky  &gt;  American Whiskey  &gt;  Rye Whiskey</g:product_type>
      <g:product_type>World Whisky  &gt;  American Whiskey  &gt;  Tennessee Whiskey</g:product_type>
      <g:product_type>World Whisky  &gt;  Australia  &gt;  Starward</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Canada  &gt;  JP Wiser&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  England  &gt;  The Lakes Distillery</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Ireland  &gt;  Bushmills</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Ireland  &gt;  Dunville&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Ireland  &gt;  Jameson</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Ireland  &gt;  Midleton</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Ireland  &gt;  Paddy</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Ireland  &gt;  Teeling</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Ireland  &gt;  Tullamore DEW</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Ireland  &gt;  Writer&apos;s Tears</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Ireland</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Japan  &gt;  Drinks by the Dram</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Japan  &gt;  Fuji</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Japan  &gt;  Hatozaki</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Japan  &gt;  Hibiki</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Japan  &gt;  House of Suntory</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Japan  &gt;  Ichiro&apos;s Malt</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Japan  &gt;  Mars</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Japan  &gt;  Nikka</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Japan  &gt;  Toki</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  Japan</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  New Zealand</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  The Last Drop Distillers</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  USA  &gt;  Jack Daniel&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend  &gt;  USA  &gt;  Sazerac</g:product_type>
      <g:product_type>World Whisky  &gt;  Blend</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Denmark  &gt;  Stauning</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  England  &gt;  Bimber</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  England  &gt;  The Lakes Distillery</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  England</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  France  &gt;  Alfred Giraud</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Ireland  &gt;  Bushmills</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Ireland  &gt;  Jameson</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Ireland  &gt;  Roe And Co</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Ireland  &gt;  Slane</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Japan  &gt;  Hatozaki</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Japan  &gt;  Hibiki</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Japan  &gt;  Ichiro&apos;s Malt</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Japan  &gt;  Mars</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Japan  &gt;  Taketsuru</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Japan  &gt;  The Last Drop Distillers</g:product_type>
      <g:product_type>World Whisky  &gt;  Blended Malt  &gt;  Japan</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  1792</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Angel&apos;s Envy</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Basil Hayden&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Benchmark</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Blanton&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Booker&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Buffalo Trace</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Bulleit</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Eagle Rare</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  EH Taylor</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Elijah Craig</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Elmer T Lee</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Evan Williams</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  FEW</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Four Roses</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  George T. Stagg</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Heaven Hill</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Hudson</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Jack Daniel&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Jim Beam</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Kentucky Owl</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Knob Creek</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Leiper&apos;s Fork</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Maker&apos;s Mark</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Michter&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Old Rip Van Winkle</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Pappy Van Winkle</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Stagg Jr</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Van Winkle</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  W.L. Weller</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Widow Jane</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA  &gt;  Woodford Reserve</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon  &gt;  USA</g:product_type>
      <g:product_type>World Whisky  &gt;  Bourbon</g:product_type>
      <g:product_type>World Whisky  &gt;  Canada</g:product_type>
      <g:product_type>World Whisky  &gt;  Canadian Whisky</g:product_type>
      <g:product_type>World Whisky  &gt;  Corn  &gt;  England  &gt;  Oxford Artisan Distillery</g:product_type>
      <g:product_type>World Whisky  &gt;  Corn  &gt;  USA  &gt;  Balcones</g:product_type>
      <g:product_type>World Whisky  &gt;  Corn  &gt;  USA</g:product_type>
      <g:product_type>World Whisky  &gt;  Corn</g:product_type>
      <g:product_type>World Whisky  &gt;  England  &gt;  Oxford Artisan Distillery</g:product_type>
      <g:product_type>World Whisky  &gt;  England</g:product_type>
      <g:product_type>World Whisky  &gt;  English Whisky</g:product_type>
      <g:product_type>World Whisky  &gt;  Fiji</g:product_type>
      <g:product_type>World Whisky  &gt;  Grain  &gt;  Australia  &gt;  Starward</g:product_type>
      <g:product_type>World Whisky  &gt;  Grain  &gt;  Canada</g:product_type>
      <g:product_type>World Whisky  &gt;  Grain  &gt;  England  &gt;  Oxford Artisan Distillery</g:product_type>
      <g:product_type>World Whisky  &gt;  Grain  &gt;  England</g:product_type>
      <g:product_type>World Whisky  &gt;  Grain  &gt;  Ireland  &gt;  Teeling</g:product_type>
      <g:product_type>World Whisky  &gt;  Grain  &gt;  Ireland</g:product_type>
      <g:product_type>World Whisky  &gt;  Grain  &gt;  Japan  &gt;  Fuji</g:product_type>
      <g:product_type>World Whisky  &gt;  Grain  &gt;  Japan  &gt;  House of Suntory</g:product_type>
      <g:product_type>World Whisky  &gt;  Grain  &gt;  Japan  &gt;  Nikka</g:product_type>
      <g:product_type>World Whisky  &gt;  Grain  &gt;  Rest of the World  &gt;  Bain&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Indian Whisky</g:product_type>
      <g:product_type>World Whisky  &gt;  Ireland  &gt;  J.J. Corry</g:product_type>
      <g:product_type>World Whisky  &gt;  Ireland  &gt;  Jameson</g:product_type>
      <g:product_type>World Whisky  &gt;  Ireland  &gt;  Teeling</g:product_type>
      <g:product_type>World Whisky  &gt;  Ireland</g:product_type>
      <g:product_type>World Whisky  &gt;  Japan  &gt;  Chichibu</g:product_type>
      <g:product_type>World Whisky  &gt;  Japan  &gt;  House of Suntory</g:product_type>
      <g:product_type>World Whisky  &gt;  Japan  &gt;  Ichiro&apos;s Malt</g:product_type>
      <g:product_type>World Whisky  &gt;  Japan  &gt;  Kurayoshi</g:product_type>
      <g:product_type>World Whisky  &gt;  Japan  &gt;  Mars</g:product_type>
      <g:product_type>World Whisky  &gt;  Japan</g:product_type>
      <g:product_type>World Whisky  &gt;  Japanese Whisky</g:product_type>
      <g:product_type>World Whisky  &gt;  Liqueur  &gt;  England</g:product_type>
      <g:product_type>World Whisky  &gt;  Liqueur  &gt;  Ireland  &gt;  Baileys</g:product_type>
      <g:product_type>World Whisky  &gt;  Liqueur  &gt;  Ireland</g:product_type>
      <g:product_type>World Whisky  &gt;  Liqueur  &gt;  USA  &gt;  Evan Williams</g:product_type>
      <g:product_type>World Whisky  &gt;  Liqueur  &gt;  USA  &gt;  Jack Daniel&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Liqueur  &gt;  USA  &gt;  Jim Beam</g:product_type>
      <g:product_type>World Whisky  &gt;  Liqueur  &gt;  USA  &gt;  Southern Comfort</g:product_type>
      <g:product_type>World Whisky  &gt;  Liqueur  &gt;  USA</g:product_type>
      <g:product_type>World Whisky  &gt;  Rest of the World</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  Australia</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  Canada  &gt;  Lot 40</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  Denmark  &gt;  Stauning</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  England  &gt;  Oxford Artisan Distillery</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  England</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  Finland  &gt;  Kyro</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  EH Taylor</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  FEW</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  Hudson</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  Jack Daniel&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  Jim Beam</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  Knob Creek</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  Michter&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  Rabbit Hole</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  Sazerac</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  Thomas H. Handy</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  WhistlePig</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA  &gt;  Woodford Reserve</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye  &gt;  USA</g:product_type>
      <g:product_type>World Whisky  &gt;  Rye</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Australia  &gt;  Starward</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Australia</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Denmark  &gt;  Stauning</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  England  &gt;  Bimber</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  England  &gt;  Cotswolds</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  England  &gt;  Filey Bay</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  England  &gt;  Gulliver&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  England  &gt;  The English Whisky Company</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  England  &gt;  The Lakes Distillery</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  England  &gt;  White Peak Distillery</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  England</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Finland  &gt;  Kyro</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Finland</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  France  &gt;  Alfred Giraud</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  France</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  India  &gt;  Amrut</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  India  &gt;  Indri</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  India  &gt;  Paul John</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  Bushmills</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  Dingle</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  Dunville&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  J.J. Corry</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  Jameson</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  Midleton</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  Redbreast</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  Teeling</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  The Irishman</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  Tullamore DEW</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland  &gt;  Waterford</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Ireland</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Island  &gt;  Tobermory</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Islay  &gt;  Bunnahabhain</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Italy</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Chichibu</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Fuji</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Hakushu</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Hatozaki</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Hibiki</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  House of Suntory</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Kanosuke</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Karuizawa</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Kurayoshi</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Mars</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Miyagikyo</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Nikka</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Yamazaki</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan  &gt;  Yoichi</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Japan</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  New Zealand</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Rest of the World  &gt;  Amrut</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Rest of the World  &gt;  Paul John</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Rest of the World  &gt;  Prakaan</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Rest of the World</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Taiwan  &gt;  Kavalan</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  USA  &gt;  Blanton&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  USA  &gt;  Maker&apos;s Mark</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  USA  &gt;  Pappy Van Winkle</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  USA  &gt;  Westward</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  USA  &gt;  Woodford Reserve</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  USA</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt  &gt;  Wales  &gt;  Penderyn</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Malt</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Pot Still  &gt;  Ireland  &gt;  Dingle</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Pot Still  &gt;  Ireland  &gt;  Hinch</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Pot Still  &gt;  Ireland  &gt;  J.J. Corry</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Pot Still  &gt;  Ireland  &gt;  Jameson</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Pot Still  &gt;  Ireland  &gt;  Midleton</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Pot Still  &gt;  Ireland  &gt;  Mitchell and Son</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Pot Still  &gt;  Ireland  &gt;  Old Comber</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Pot Still  &gt;  Ireland  &gt;  Powers</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Pot Still  &gt;  Ireland  &gt;  Redbreast</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Pot Still  &gt;  Ireland  &gt;  Teeling</g:product_type>
      <g:product_type>World Whisky  &gt;  Single Pot Still  &gt;  Ireland</g:product_type>
      <g:product_type>World Whisky  &gt;  Swedish Whisky</g:product_type>
      <g:product_type>World Whisky  &gt;  Tennessee  &gt;  USA  &gt;  Jack Daniel&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  Tennessee  &gt;  USA</g:product_type>
      <g:product_type>World Whisky  &gt;  That Boutique-y Whisky Company</g:product_type>
      <g:product_type>World Whisky  &gt;  USA  &gt;  Jack Daniel&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  USA  &gt;  Michter&apos;s</g:product_type>
      <g:product_type>World Whisky  &gt;  USA  &gt;  Widow Jane</g:product_type>
      <g:product_type>World Whisky  &gt;  USA</g:product_type>
      <g:product_type>World Whisky  &gt;  Welsh Whisky</g:product_type>
      <g:product_type>World Whisky</g:product_type>
      <g:product_type>World&apos;s Strongest Spirits</g:product_type>
"""

# --- Whisky-bottle classification -------------------------------------------
#
# Feeds disagree about categories: the same bottle can sit under "Old & Rare"
# in one feed and "Scotch Whisky > ..." in another, and container categories
# ("Spirits & Liqueurs", "Gift Ideas", "1926", "New Arrivals") hold anything.
# So the decision is made from several signals, strongest veto first:
#   1. size: must be one bottle, 20cl-5l (rejects 5cl minis, multipacks, oz flasks)
#   2. title: merchandise/gift/book nouns and liqueur/gin/vodka nouns veto
#   3. category: a specific non-whisky category vetoes
#   4. positive evidence: a whisky category or a whisky word in the title is
#      required to accept. Google category "1926" is NOT used: it also holds
#      ports, syrups, Moutai and Metaxa.

# Whole category segments that prove the product is not whisky.
NON_WHISKY_SEGMENTS = {
    "gin", "rum", "vodka", "tequila", "mezcal", "cognac", "brandy",
    "cognac / brandy", "armagnac", "calvados", "absinthe", "aquavit",
    "arrack", "baijiu", "cachaca", "eaux de vie", "fruit brandy", "grappa",
    "jenever", "pisco", "poitin", "sotol", "shochu", "schnapps", "moonshine",
    "liqueur", "liqueurs", "vermouth", "bitters", "wine", "red wine",
    "dessert wine", "fruit wine", "sparkling wine", "champagne",
    "champagne & wine", "fortified wine", "other fortified", "port", "sherry",
    "madeira", "mead", "sake", "cider", "beer", "bottled cocktails",
    "mixed drinks", "mixers", "ready to drink", "syrup", "syrups and cordials",
    "purees", "fruit purees", "concentrate", "no alcohol", "low alcohol",
    "glassware", "glencairn", "barware", "accessories", "books", "whisky books",
    "cigars", "food", "fudge", "boxes", "miniatures", "tasting set",
    "drinks by the dram", "noble isle", "oak & ember", "eteaket",
    "ovenbird coffee roasters co.", "bonzer",
}

# Whole category segments that prove the product is whisky.
WHISKY_SEGMENTS = {
    "whisky", "whiskey", "whiskies", "scotch whisky", "world whisky",
    "single malt", "single malt whisky", "blended malt", "blended whisky",
    "blend", "grain", "grain whisky", "new make spirit", "single pot still",
    "bourbon", "rye", "corn", "tennessee", "american whiskey", "bourbon whiskey",
    "rye whiskey", "kentucky whiskey", "tennessee whiskey", "japanese whisky",
    "irish whiskey", "english whisky", "welsh whisky", "swedish whisky",
    "indian whisky", "canadian whisky", "cask strength whisky",
    "scotch whisky regions", "stylish whiskies", "independent bottlers",
    "speyside", "highland", "highlands", "lowland", "lowlands", "islay",
    "island", "islands", "campbeltown", "scotland", "whisky",
}
# Container categories ("spirit", "spirits & liqueurs", "gift ideas", "old & rare",
# "limited editions", "new arrivals", "special offers", "feature", "1926", ...) are
# neither veto nor evidence: the title decides.

# Merchandise, gifts, books and other non-liquid items. Any match vetoes.
NON_BOTTLE_TITLE = re.compile(
    r"\b(?:glass(?:es)?|tumbler|goblet|copita|quaich|tankard|mug|flask|"
    r"stopper|pourer|coaster|ice\s*(?:bucket|stones?|mould)|whisky\s*stones?|"
    r"yearbook|year\s*book|jigsaw|puzzle|map|diffuser|candle|fudge|"
    r"crackers?|loose\s*leaf|tea\s*$|hamper|keyring|tray|"
    r"advent\s*calendar|subscription|voucher|gift\s*card|t-shirt|shirt|"
    r"gift\s*(?:set|pack|box)|tasting\s*(?:set|pack)|selection\s*box|"
    r"sample\s*(?:set|pack|box|kit)|miniatures?|multi[-\s]?pack|bundle|"
    r"decanter\s+(?:with|set|and)|with\s+(?:two\s+)?glass(?:es)?)\b",
    re.IGNORECASE,
)

# A whisky word anywhere in the title is positive evidence and suppresses
# the weaker spirit-name veto.
WHISKY_WORD = re.compile(
    r"\b(?:whisk(?:e)?y|whisk(?:e)?ies|bourbon|scotch|single\s+malt|"
    r"blended\s+malt|rye)\b",
    re.IGNORECASE,
)

# Spirit words used as a cask or finish descriptor ("Rum Cask Finish",
# "Cognac Cask", "Stout Cask Finish", "Rum Wood Finish") describe a whisky.
# They are masked out before the non-whisky title checks.
CASK_CONTEXT = re.compile(
    r"\b(?:gin|rum|vodka|tequila|mezcal|cognac|armagnac|calvados|stout|beer|"
    r"cider|port|sherry|wine|madeira|sauternes|marsala|banyuls|tokaji|"
    r"oloroso|pedro ximenez|px|bourbon|rye|mizunara)\b"
    r"(?:\s*(?:&|and)\s*[\w'-]+(?:\s+[\w'-]+){0,3})?"
    r"(?=\s+(?:cask|casks|barrel|wood|finish|matured|maturation|influence|"
    r"aged|edition|expression))"
    r"|\b(?:cask|barrel|wood|finish|matured)\s+(?:of\s+|finish\s+)?"
    r"(?:gin|rum|vodka|tequila|mezcal|cognac|armagnac|calvados|stout|beer|"
    r"cider|port|sherry|wine|madeira)\b",
    re.IGNORECASE,
)

# Product nouns that a whisky never has as its head. Always veto.
# Deliberately NOT included:
#   - "cream" alone ("Teacher's Highland Cream", "Rhubarb Crumble & Cream")
#   - "port" / "sherry" / "ale" (Port Charlotte, Talisker Port Ruighe, Macallan Sherry Oak,
#     Teeling Amber Ale Cask Finish)
STRONG_NON_WHISKY_TITLE = re.compile(
    r"\b(?:liqueurs?|cream\s+liqueur|bourbon\s+cream|irish\s+cream|spirit\s+drink|"
    r"bitters?|cocktails?|tonic|scotch\s+ale|pale\s+ale|india\s+pale\s+ale|"
    r"beer|lager|gin|vodka|tequila|mezcal|absinthe|grappa|pisco|cachaca|"
    r"aquavit|jenever|shochu|baijiu|sotol|schnapps)\b",
    re.IGNORECASE,
)
# Spirit-name words: veto only when the title has no whisky word
# ("Smokehead Rum Rebel Single Malt Whisky", "Killowen Rum & Raisin Irish Whiskey" are whiskies).
SPIRIT_NAME_NON_WHISKY_TITLE = re.compile(
    r"\b(?:rum|cognac|armagnac|calvados|stout|cider|madeira)\b",
    re.IGNORECASE,
)
# Unaged or new-make spirit ("Jack Daniel's Unaged Tennessee Rye Spirit",
# "New York Distilling Company 2 Year Old Rye Spirit"). Titles ending in "Spirit"
# are not bottled whisky unless the category already says whisky. Checked
# against the feeds: the only matches are Master of Malt's "Spirit" bucket.
UNAGED_SPIRIT_TITLE = re.compile(r"\bspirit\s*$", re.IGNORECASE)
# New-make and botanical spirits are never bottled whisky, even when the feed
# category says "Whisky" (Loch Fyne and The Whisky Shop list these under whisky categories).
NEW_MAKE_OR_BOTANICAL_TITLE = re.compile(r"\b(?:new\s+make|botanical\s+spirit)\b", re.IGNORECASE)

SINGLE_BOTTLE_SIZE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(ml|cl|l|litre|liter)\s*$", re.IGNORECASE)
UNIT_TO_ML = {"ml": 1.0, "cl": 10.0, "l": 1000.0, "litre": 1000.0, "liter": 1000.0}
MIN_BOTTLE_ML, MAX_BOTTLE_ML = 200.0, 5000.0


def _segments(product_type: str) -> list[str]:
    return [s.strip().casefold() for s in product_type.split(">") if s.strip()]


def _bottle_ml(size: str) -> float | None:
    match = SINGLE_BOTTLE_SIZE.match(size or "")
    if not match:
        return None
    return float(match.group(1)) * UNIT_TO_ML[match.group(2).lower()]


def _non_whisky_title_word(title: str) -> str | None:
    masked = CASK_CONTEXT.sub(" ", title)
    match = STRONG_NON_WHISKY_TITLE.search(masked)
    if match:
        return match.group(0)
    if not WHISKY_WORD.search(title):
        match = SPIRIT_NAME_NON_WHISKY_TITLE.search(masked)
        if match:
            return match.group(0)
    return None


def classify_entry(entry) -> tuple[bool, str]:
    """Return (is_whisky_bottle, reason) for a feed entry. Reasons are for auditing."""
    title = " ".join((entry.get("title") or "").split())
    if not title:
        return False, "no-title"

    ml = _bottle_ml(entry.get("g_size", ""))
    if ml is None:
        return False, "size-not-single-bottle"
    if not MIN_BOTTLE_ML <= ml <= MAX_BOTTLE_ML:
        return False, "size-out-of-range"

    if NON_BOTTLE_TITLE.search(title):
        return False, "non-bottle-title"
    if _non_whisky_title_word(title):
        return False, "non-whisky-title"
    if NEW_MAKE_OR_BOTANICAL_TITLE.search(title):
        return False, "new-make-or-botanical-title"

    path = _segments(entry.get("g_product_type", ""))
    for segment in path:
        if segment in NON_WHISKY_SEGMENTS:
            return False, f"non-whisky-category:{segment}"

    if any(segment in WHISKY_SEGMENTS for segment in path):
        return True, "whisky-category"
    if UNAGED_SPIRIT_TITLE.search(title):
        return False, "unaged-spirit-title"
    if WHISKY_WORD.search(title):
        return True, "whisky-title"
    return False, "no-whisky-evidence"


def is_whisky_bottle(entry) -> bool:
    """Return whether a feed entry is a single whisky bottle."""
    return classify_entry(entry)[0]


# --- Matching: one key per physical bottle across retailers -------------------
# Two listings match when distillery, bottle size and the remaining "identity"
# words agree. Descriptor words that retailers add or drop (region, "Single Malt
# Scotch Whisky", "Limited Edition", "70cl") are removed. Age, cask numbers and
# distinguishing names (Smoky, Caol Ila Moch, PX) are kept.

_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "twenty one": 21, "twenty two": 22,
    "twenty five": 25, "thirty": 30, "forty": 40, "fifty": 50,
}
_MATCH_NOISE_WORDS = frozenset({
    "the", "a", "an", "of", "and", "by", "with", "in", "x", "single", "malt", "malts",
    "scotch", "whisky", "whiskey", "whiskies",
    "year", "years", "yr", "yrs", "yo", "old", "limited", "edition", "exclusive",
    "release", "bottling", "bottled", "collection",
    # "grain", "rye", "bourbon", "blended", "cask", "strength" are NOT noise: they separate
    # different bottles (Single Grain vs Single Malt, Rye vs Bourbon, Cask Strength vs
    # standard). "malt" stays noise because "Single Malt" is often present or absent for
    # the same bottle.
    "speyside", "islay", "highland", "highlands", "lowland", "lowlands",
    "campbeltown", "island", "islands", "scotland", "japan", "japanese", "irish",
    "american", "bottle", "cl", "ml", "l", "litre", "liter", "per",
})
_VOLUME = re.compile(r"\b\d+(?:\.\d+)?\s*(?:cl|ml|l|litre|liter)\b", re.IGNORECASE)
_AGE = re.compile(r"\b(\d{1,2})\s*(?:year|yr)s?\s*(?:old)?\b", re.IGNORECASE)
_BARE_YO = re.compile(r"\b(\d{1,2})\s*yo\b", re.IGNORECASE)


def _key_tokens(text: str) -> list[str]:
    text = text.casefold().replace("\u2019", "'")
    text = _VOLUME.sub(" ", text)
    text = _AGE.sub(lambda m: f" {int(m.group(1))} ", text)
    text = _BARE_YO.sub(lambda m: f" {int(m.group(1))} ", text)
    text = re.sub(r"#\s*(\d+)", lambda m: f" cask{m.group(1)} ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    for word, number in sorted(_NUMBER_WORDS.items(), key=lambda kv: -len(kv[0])):
        text = re.sub(rf"\b{word}\b", str(number), text)
    tokens = []
    for token in text.split():
        if token.isdigit():
            tokens.append(f"n{int(token)}")
        elif token not in _MATCH_NOISE_WORDS:
            tokens.append(token)
    return tokens


def _volume_key(size: str) -> str:
    ml = _bottle_ml(size)
    return str(round(ml)) if ml is not None else ""


def distillery_key(distillery: str) -> str:
    """Normalised distillery: "The Macallan" == "Macallan", "Allt a'Bhainne" == "Allt-a-Bhainne".

    Unlike title tokens, region words are kept, so "Highland Park" stays "highland-park".
    """
    text = re.sub(r"[^a-z0-9]+", " ", distillery.casefold().replace("'", "")).split()
    if text[:1] == ["the"] and len(text) > 1:
        text = text[1:]
    return "-".join(text)


def match_key(distillery: str, title: str, size: str) -> str:
    """Return a key identifying one bottle; equal keys mean probably the same product.

    Identity is the distillery, the bottle size in ml, and the sorted set of
    remaining title tokens after descriptor words and the distillery name are removed.
    Listings with no usable size get an empty volume and are not matched across sizes.

    Deliberately strict: tokens must match exactly, with no fuzzy matching, so near
    misses become separate products (duplicates) rather than wrong pairings.
    """
    distillery_tokens = set(_key_tokens(distillery))
    identity = sorted(set(t for t in _key_tokens(title) if t not in distillery_tokens))
    return "|".join([
        distillery_key(distillery),
        _volume_key(size),
        " ".join(identity),
    ])

class Product(BaseModel):
    name: str
    distillery: str
    brand: str
    buy_url: str
    image_url: str
    size: str = ""
    gtin: str = ""
    match_key: str = ""


class AdtractionSource(Source):
    def __init__(self, brand: str):
        self.brand = brand


    def run(self):
        feed = feedparser.parse(sys.stdin.read())
        for entry in feed.entries:
            if not is_whisky_bottle(entry):
                continue

            if not entry["g_brand"]:
                continue

            print(f"Processing {entry['title']}", file=sys.stderr)

            yield Product(
                name=entry["title"],
                distillery=entry["g_brand"],
                brand=self.brand,
                buy_url=entry["link"],
                image_url=entry["g_image_link"],
                size=entry.get("g_size", ""),
                gtin=entry.get("g_gtin", ""),
                match_key=match_key(entry["g_brand"], entry["title"], entry.get("g_size", "")),
            )


def path_slug(text: str) -> str:
    """Filesystem- and make-safe slug; distinct match keys give distinct slugs in practice."""
    return re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-")


def product_dir(match_key_value: str) -> Path:
    """<distillery>/<size-and-identity> for a match key, e.g. benriach/700-n12-smoky."""
    distillery, size, identity = match_key_value.split("|", 2)
    return Path(distillery or "unknown") / (path_slug(f"{size} {identity}") or "unknown")


def product_path(product: Product, root: Path) -> Path:
    """01-Products/<distillery>/<size-identity>/<retailer>-<gtin or title hash>.json.

    One folder per bottle. The GTIN (or a title hash when missing) keeps distinct
    listings from one retailer apart when they share a match key, instead of overwriting.
    """
    suffix = product.gtin or hashlib.sha1(product.name.encode()).hexdigest()[:10]
    return root / "01-Products" / product_dir(product.match_key) / f"{path_slug(product.brand)}-{suffix}.json"


if __name__ == "__main__":
    brand = sys.argv[1]
    source = AdtractionSource(brand)
    root = Path(__file__).parent.parent
    for product in source.run():
        out_file_path = product_path(product, root)
        os.makedirs(out_file_path.parent, exist_ok=True)
        (out_file_path.parent / "product.touch").touch()
        with open(out_file_path, "w") as f:
            f.write(product.model_dump_json(indent=2))
