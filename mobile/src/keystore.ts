import * as SecureStore from "expo-secure-store";

const KEY = "device_key";

export const readKey = () => SecureStore.getItemAsync(KEY);
export const keepKey = (value: string) => SecureStore.setItemAsync(KEY, value);
export const forgetKey = () => SecureStore.deleteItemAsync(KEY);
