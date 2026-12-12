const KEY = "device_key";

export const readKey = async () => sessionStorage.getItem(KEY);
export const keepKey = async (value: string) => sessionStorage.setItem(KEY, value);
export const forgetKey = async () => sessionStorage.removeItem(KEY);
