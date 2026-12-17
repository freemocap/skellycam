import React from 'react';
import {Provider} from 'react-redux';
import {camerasHost, store} from '@/store';
import {CamerasHostProvider} from '@skellycam/cameras';
import {ServerContextProvider} from "@/services/server/ServerContextProvider";
import {AppContent} from "@/layout/AppContent";


function App() {
    return (
        <Provider store={store}>
            <ServerContextProvider>
                <CamerasHostProvider host={camerasHost}>
                    <AppContent/>
                </CamerasHostProvider>
            </ServerContextProvider>
        </Provider>
    );
}

export default App;
