
from funzioni import f_logo
from funzioni import f_shapefile
from funzioni import f_colorbar_arpal
from funzioni import f_printa_tempo_trascorso
from funzioni import scale_bar
import os
import time
import rasterio

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import cartopy.crs as ccrs

import matplotlib.font_manager as mfont
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.colors import BoundaryNorm

lista_possibili_cartelle_lavoro = [
    '/media/daniele/Daniele2TB/test/radar+anemometri',
    '/run/media/daniele.carnevale/Daniele2TB/test/radar+anemometri',
]

lista_possibili_cartelle_tiff = [
    '/mnt/ARC_STORICO/RADAR/ARCHIVIO_RADAR_RMI',  # DPC
    '/media/daniele/Daniele2TB/varie/piccolo_ARC_STORICO/RADAR/ARCHIVIO_RADAR_DPC/MCM'
]

cartella_lavoro = [
    x for x in lista_possibili_cartelle_lavoro if os.path.exists(x)][0]
os.chdir(cartella_lavoro)
del (lista_possibili_cartelle_lavoro)


cartella_tiff = [
    x for x in lista_possibili_cartelle_tiff if os.path.exists(x)][0]
del (lista_possibili_cartelle_tiff)

font_da_usare = 'Helvetica'  # Helvetica, NotesEsa
font_files = mfont.findSystemFonts(fontpaths=f'./font/{font_da_usare}')
for font_file in font_files:
    mfont.fontManager.addfont(font_file)

plt.rc('font', family=font_da_usare, weight='normal', size=8)

# %% Parametri fissi
titolo_principale = 'prova'

# xb, yb, fsize = 0.666, 0.145, 6
xb, yb, fsize = 0.683, 0.145, 5

# %%
# pd.to_datetime(config.get('CONFIG', 'data_inizio_LOCAL'))
data_inizio_LOCAL = pd.to_datetime('2025-09-01 00:00:00')
# pd.to_datetime(config.get('CONFIG', 'data_fine_LOCAL'))
data_fine_LOCAL = pd.to_datetime('2025-09-03 00:00:00')
lista_tempi_LOCAL = pd.date_range(
    data_inizio_LOCAL, data_fine_LOCAL, freq='5min')

data_inizio_UTC = pd.to_datetime(
    data_inizio_LOCAL.tz_localize('Europe/Rome').tz_convert('UTC'))
data_fine_UTC = pd.to_datetime(
    data_fine_LOCAL.tz_localize('Europe/Rome').tz_convert('UTC'))
lista_tempi_UTC = pd.date_range(data_inizio_UTC, data_fine_UTC, freq='5min')

# %%
t_inizio = time.time()

# Creazione dizionario subset
lista_percorsi_tiff = []

for t_UTC in lista_tempi_UTC:
    percorso = f'{cartella_tiff}/{t_UTC.year}/{t_UTC.month:02d}/{t_UTC.day:02d}/RMI{t_UTC.year}{t_UTC.month:02d}{t_UTC.day:02d}{t_UTC.hour:02d}{t_UTC.minute:02d}.tif'
    if not os.path.exists(percorso):
        print(f'{percorso} non esiste')

    lista_percorsi_tiff.append(percorso)

del (t_UTC, percorso)

dict_data = {x: None for x in lista_tempi_UTC}

for percorso, tempo_UTC in zip(lista_percorsi_tiff, lista_tempi_UTC):

    if not os.path.exists(percorso):
        dict_data[tempo_UTC] = data_zero  # ignoro questo errore
        continue

    with rasterio.open(percorso) as src:
        data = src.read(1)  # Legge la prima banda

        data_zero = np.zeros(shape=data.shape)

        # if os.path.exists(f"{cartella_output_figure}/{str(tempo_UTC).split('+')[0].replace(' ', '_').replace(':', '-')}.png"):
        #     continue

        # print(tempo_UTC)
        # plt.imshow(data)
        # plt.title(str(tempo_UTC))
        # plt.savefig(f"{cartella_output_figure}/{str(tempo_UTC).split('+')[0].replace(' ', '_').replace(':', '-')}.png", dpi=300, format='png', bbox_inches='tight')
        # plt.close()
        # continue

        data[data == -9999.0] = 0

        data_orig = src.read(1)
        data_orig = np.where(data_orig == -9999.0, 0, 1)

        transform = src.transform  # Matrice di trasformazione affine
        # crs = src.crs  # Sistema di riferimento delle coordinate
        altezza, larghezza = data.shape  # Prendo le dimensioni

        # Per avere informazioni sui metadati (non mi servono, li commento)
        # meta = src.meta
        # profile = src.profile
        # tags = src.tags()

    # Prendo gli indici di ogni cella
    righe, colonne = np.meshgrid(
        np.arange(altezza), np.arange(larghezza), indexing='ij')

    # Converto questi indici in coordinate
    lon, lat = rasterio.transform.xy(
        transform, righe, colonne, offset='center')
    lon, lat = np.reshape(lon, (altezza, larghezza)), np.reshape(
        lat, (altezza, larghezza))

    dict_data[tempo_UTC] = data / 12

# %%
# Calcolo le cumulate su 1 ora a finesta mobile di 5 minuti

for tempo_UTC in lista_tempi_UTC[1:]:

    # range_finesta = pd.date_range(tempo_UTC, tempo_UTC + pd.Timedelta('55min'), freq='5min')

    # data_tot = np.zeros(shape=data.shape)

    # for ora_UTC in range_finesta:
    #     print(ora_UTC)
    #     data_tot = data_tot + dict_data[ora_UTC]

    # Plot della cumulata su 1 ora
    fig = plt.figure(figsize=(6, 4))
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
    ax.set_extent((7.2, 10.5, 43.1, 45.4))

    colorbar = [[color / 255 for color in liste]
                for liste in [list(x) for x in f_colorbar_arpal('colori')[1:-1]]]
    colorbar = LinearSegmentedColormap.from_list(
        'colorbar_radar', colorbar, len(colorbar))
    colorbar.set_over(np.array(f_colorbar_arpal('colori')[-1]) / 255)
    norm = BoundaryNorm(f_colorbar_arpal('bounds')['5min'], colorbar.N)

    plot_radar = ax.contourf(lon,
                             lat,
                             dict_data[tempo_UTC],
                             levels=f_colorbar_arpal('bounds')['5min'],
                             extend='max',
                             cmap=colorbar,
                             norm=norm,
                             zorder=-1)

    cbar = plt.colorbar(plot_radar,
                        drawedges=True,
                        pad=0.03,
                        ticks=f_colorbar_arpal('bounds')['5min'])

    cbar.set_label('mm/5min', fontsize=10)
    cbar.ax.tick_params(axis='y', which='both', length=0)
    # cbar.ax.set_yticklabels(f_colorbar_arpal('bounds')['5min'][0:1] + [' ' if f_colorbar_arpal('bounds')['5min'][1:].index(x) % 2 == 0 else x for x in f_colorbar_arpal('bounds')['5min'][1:]])
    cbar.ax.set_yticklabels(f_colorbar_arpal('bounds')['5min'], fontsize=6)

    # Righello --> scale ruler (distance scale)
    scale_bar(ax, 50, location=(0.11, 0.015), linewidth=1.5)

    # Shapefile
    plotta_aree_allertamento = True
    plotta_comprensori = False
    f_shapefile(ax, plotta_aree_allertamento, plotta_comprensori)

    # Logo ARPAL
    f_logo(ax)

    # Titolo
    str_tempo_0 = (
        lista_tempi_LOCAL[0] - pd.Timedelta(hours=1)).strftime('%H:%M %d-%m-%Y')
    str_tempo_1 = lista_tempi_LOCAL[-1].strftime('%H:%M %d-%m-%Y')
    # plt.title(f"{titolo_principale}\nDalle {str_tempo_0.split()[0]} del {str_tempo_0.split()[1]} alle {str_tempo_1.split()[0]} del {str_tempo_1.split()[1]} locali", loc='left', fontsize=9)
    plt.title(f"{str(tempo_UTC)}")

    # Box
    # ax.text(xb, yb, f"Massimo su 1 km²: {int(data_tot.max().round(0))} mm", transform=fig.transFigure, color='black', fontsize=fsize, ha='center', bbox=dict(pad=1.5, facecolor='orange', edgecolor='black', linewidth=0.5, alpha=0.8))

    # Maschera dei confini radar
    # ax.imshow(np.ones(maschera_radar.shape),
    #           cmap='gray',
    #           alpha=np.where(maschera_radar == 0, 0.3, 0), # dove non c'è mai stato un dato valido, alpha=0.3, altrimenti trasparente
    #           transform=ccrs.PlateCarree(),
    #           origin='upper',
    #           extent=ax.get_extent())

    ax.set_aspect('auto', adjustable=None)
    # plt.savefig(f"{cartella_output_figure}/cumulata_intero_evento.png", dpi=300, format='png', bbox_inches='tight')
    plt.show()
    plt.close()

f_printa_tempo_trascorso(t_inizio, time.time())

print('\n\nDone')
