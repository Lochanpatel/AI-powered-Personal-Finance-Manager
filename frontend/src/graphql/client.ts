import { ApolloClient, HttpLink, InMemoryCache, from } from '@apollo/client'
import { setContext } from '@apollo/client/link/context'

const httpLink = new HttpLink({ uri: import.meta.env.VITE_GRAPHQL_URL ?? 'http://localhost:8000/graphql' })
const authLink = setContext((_, { headers }) => {
  const token = localStorage.getItem('financeai.access')
  return { headers: { ...headers, ...(token ? { authorization: `Bearer ${token}` } : {}) } }
})

export const client = new ApolloClient({ link: from([authLink, httpLink]), cache: new InMemoryCache() })
