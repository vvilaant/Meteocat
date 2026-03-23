import requests
import pandas as pd

class Meteocat:
    '''
    Interfície per a l'API de Meteocat. Permet obtenir prediccions meteorològiques
    per a municipis de Catalunya a 8 dies vista o 72 hores vista.
    '''
    URL_BASE: str = "https://api.meteo.cat/"
    URL_PRONOSTICS: str = URL_BASE + "pronostic/v1/"
    URL_MUNICIPAL: str = URL_PRONOSTICS + "municipal/"
    URL_MUNICIPAL_HORARIA: str = URL_PRONOSTICS + "municipalHoraria/"
    PATH_MUNICIPIS: str = "Meteocat/data/mpiscatalunya.csv"

    def __init__(self, clau: str):
        '''
        Constructor de la classe Meteocat.
        
        :param clau: Clau d'accés a l'API de Meteocat.
        :type clau: str
        '''
        self.__CLAU = clau

        df = pd.read_csv(self.PATH_MUNICIPIS)
        df.set_index('Nom', inplace=True)
        self.__municipis = df['Codi'].to_dict()

    def __getCodiMunicipi(self, municipi: int | str) -> int:
        '''
        Retorna el codi del municipi donat el seu nom o el codi.
        
        :param municipi: Nom o codi del municipi.
        :return: Codi del municipi
        :rtype: int
        '''
        codi = self.__municipis.get(municipi) if isinstance(municipi, str) else municipi
        if codi is None: raise KeyError(f"Municipi '{municipi}' no trobat.")
        
        return codi
    
    def __ferPeticio(self, url: str) -> dict:
        '''
        Realitza una petició GET a l'API de Meteocat i retorna la resposta en
        format JSON.
        
        :param url: URL de l'API de Meteocat.
        :return: Resposta en format JSON.
        :rtype: dict
        '''
        resposta = requests.get(
            url,
            headers = {
                "Content-Type": "application/json",
                "X-Api-Key": self.__CLAU
            }
        )
        
        # Comprovar estat de la resposta
        if resposta.ok is False:
            raise ConnectionError(
                f"Error en la petició a l'API de Meteocat:\
                {resposta.status_code} - {resposta.text}"
            )

        return resposta.json()

    def getPronosticMunicipal(self, municipi: int | str) -> pd.DataFrame:
        '''
        Retorna la predicció meteorològica diària dels propers 8 dies per
        a un municipi de Catalunya.
        
        :param municipi: Municipi (nom o codi)
        :return: pd.DataFrame amb la predicció diària dels propers 8 dies.
        Aquest DataFrame té les següents columnes:
            - tempMax: Temperatura màxima (ºC).
            - tempMin: Temperatura mínima (ºC).
            - precipitacio: Probabilitat de precipitació (%).
            - estat: Estat del cel (codi) que serveix per obtenir la icona.
        :rtype: DataFrame
        '''
        # Determina el codi del municipi
        codi = self.__getCodiMunicipi(municipi)

        # Petició a l'API de Meteocat
        dadesJson = self.__ferPeticio(self.URL_MUNICIPAL + str(codi))

        # Comprovar que el codi rebut és correcte
        codiRebut = int(dadesJson.get("codiMunicipi"))
        if codiRebut != codi:
            raise ValueError(f"S'ha rebut el codi {codiRebut} en lloc de {codi}.")
        
        # Convertir a DataFrame
        df = pd.json_normalize(dadesJson.get("dies"))
        # Eliminar columnes de les unitats
        df.drop(
            columns=[
                'variables.tmax.unitat',
                'variables.tmin.unitat',
                'variables.precipitacio.unitat'
            ],
            inplace=True
        )
        # Reanomenar columnes
        df.rename(
            columns={
                'variables.tmax.valor': 'tempMax',
                'variables.tmin.valor': 'tempMin', 
                'variables.precipitacio.valor':'precipitacio',
                'variables.estatCel.valor': 'estatCel'
            },
            inplace=True
        )
        # Convertir les dades a tipus adequats
        try:
            df['data'] = pd.to_datetime(df['data'], format='%Y-%m-%dZ')
            df['tempMax'] = pd.to_numeric(df['tempMax'], errors='raise')
            df['tempMin'] = pd.to_numeric(df['tempMin'], errors='raise')
            df['precipitacio'] = pd.to_numeric(df['precipitacio'], errors='raise')
            df['estatCel'] = pd.to_numeric(df['estatCel'], errors='raise')
        except Exception as e:
            raise ValueError(f"Error en la conversió de dades: {e}")
        # Posar la data com a índex
        df.set_index('data', inplace=True)

        return df
    
    def getPronosticMunicipalHoraria(self, municipi: int | str) -> pd.DataFrame:
        '''
        Retorna la predicció meteorològica horària per a les properes 72 hores
        d'un municipi de Catalunya.
        
        :param municipi: Municipi (nom o codi)
        :return: pd.DataFrame amb la predicció horària per a les properes 72 hores.
        Aquest DataFrame té les següents columnes:
            - temp: Temperatura (ºC).
            - tempXafogor: Temperatura de xafogor (ºC).
            - precipitacio: precipitació (mm).
            - estatCel: Estat del cel (codi) que serveix per obtenir la icona.
            - velVent: Velocitat del vent (km/h).
            - dirVent: Direcció del vent (graus).
            - humitat: Humitat relativa (%).
        :rtype: DataFrame
        '''
        # Determina el codi del municipi
        codi = self.__getCodiMunicipi(municipi)

        # Petició a l'API de Meteocat
        dadesJson = self.__ferPeticio(self.URL_MUNICIPAL_HORARIA + str(codi))

        # Comprovar que el codi rebut és correcte
        codiRebut = int(dadesJson.get("codiMunicipi"))
        if codiRebut != codi:
            raise ValueError(
                f"S'ha rebut el codi {codiRebut} en lloc de {codi}."
            )
        
        # Convertir a DataFrame de jsons
        df = pd.json_normalize(dadesJson.get("dies"))
        # Eliminar columnes de les unitats
        df.drop(
            columns=[
                'variables.temp.unitat',
                'variables.tempXafogor.unitat',
                'variables.precipitacio.unitat',
                'variables.velVent.unitat',
                'variables.humitat.unitat',
            ],
            inplace=True
        )
        # Reanomenar columnes
        df.rename(
            columns={
                'variables.temp.valors': 'temp',
                'variables.tempXafogor.valors': 'tempXafogor', 
                'variables.precipitacio.valor':'precipitacio', # No és un typo, és així a l'API
                'variables.estatCel.valors': 'estatCel',
                'variables.velVent.valors': 'velVent',
                'variables.dirVent.valors': 'dirVent',
                'variables.humitat.valors': 'humitat'
            },
            inplace=True
        )
        # Obtenir les dades horàries de cadascuna de les variables
        df_temp = pd.concat([pd.json_normalize(js) for js in df['temp']])
        df_tempXafogor = pd.concat([pd.json_normalize(js) for js in df['tempXafogor']])
        df_precipitacio = pd.concat([pd.json_normalize(js) for js in df['precipitacio']])
        df_estatCel = pd.concat([pd.json_normalize(js) for js in df['estatCel']])
        df_velVent = pd.concat([pd.json_normalize(js) for js in df['velVent']])
        df_dirVent = pd.concat([pd.json_normalize(js) for js in df['dirVent']])
        df_humitat = pd.concat([pd.json_normalize(js) for js in df['humitat']])
        # Unir totes les dades en un únic DataFrame
        df_final = pd.DataFrame()
        try:
            df_final['data'] = pd.to_datetime(df_temp['data'], format='%Y-%m-%dT%H:%MZ')
            df_final['temp'] = pd.to_numeric(df_temp['valor'])
            df_final['tempXafogor'] = pd.to_numeric(df_tempXafogor['valor'])
            df_final['precipitacio'] = pd.to_numeric(df_precipitacio['valor'])
            df_final['estatCel'] = pd.to_numeric(df_estatCel['valor'])
            df_final['velVent'] = pd.to_numeric(df_velVent['valor'])
            df_final['dirVent'] = pd.to_numeric(df_dirVent['valor'])
            df_final['humitat'] = pd.to_numeric(df_humitat['valor'])
        except Exception as e:
            raise ValueError(f"Error en la conversió de dades: {e}")
        # Posar la data com a índex
        df_final.set_index('data', inplace=True)

        return df_final