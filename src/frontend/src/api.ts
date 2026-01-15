import axios from 'axios';

const api = axios.create({
    baseURL: '/api'
});

export const chat = async (message: string, threadId: string, userId: string) => {
    const response = await api.post('/chat', {
        message,
        thread_id: threadId,
        user_id: userId
    });
    return response.data;
};

export const getGraph = async () => {
    const response = await api.get('/graph');
    return response.data;
};

export const ingestText = async (text: string, userId: string = 'default_user') => {
    const response = await api.post('/ingest', {
        text,
        user_id: userId
    });
    return response.data;
};

export const getGraphState = async (threadId: string) => {
    const response = await api.get(`/graph/state/${threadId}`);
    return response.data;
};

export const getMemoryView = async (userId: string) => {
    const response = await api.get(`/memory/view/${userId}`);
    return response.data;
};

export const clearGraph = async () => {
    const response = await api.delete('/graph/clear');
    return response.data;
};
