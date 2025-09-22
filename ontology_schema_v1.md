# Personal Knowledge Graph Ontology v1.0

## Namespace Definitions
```turtle
@prefix pkg: <http://personalknowledgegraph.ai/ontology/> .
@prefix pkgi: <http://personalknowledgegraph.ai/instance/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
```

## Core Classes

### Content Classes
```turtle
# Base Content Class
pkg:Content a owl:Class ;
    rdfs:label "Content" ;
    rdfs:comment "Base class for all consumed content" .

pkg:Video a owl:Class ;
    rdfs:subClassOf pkg:Content ;
    rdfs:label "Video Content" .

pkg:YouTubeVideo a owl:Class ;
    rdfs:subClassOf pkg:Video ;
    rdfs:label "YouTube Video" .

# Content Metadata
pkg:Transcript a owl:Class ;
    rdfs:label "Transcript" ;
    rdfs:comment "Full or partial transcript of content" .

pkg:Summary a owl:Class ;
    rdfs:label "Summary" ;
    rdfs:comment "AI-generated summary of content" .

pkg:KeyPoint a owl:Class ;
    rdfs:label "Key Point" ;
    rdfs:comment "Important point extracted from content" .
```

### Concept & Topic Classes
```turtle
pkg:Concept a owl:Class ;
    rdfs:label "Concept" ;
    rdfs:comment "Abstract idea or topic discussed in content" .

pkg:Domain a owl:Class ;
    rdfs:label "Knowledge Domain" ;
    rdfs:comment "High-level knowledge area (e.g., AI, Philosophy)" .

pkg:Topic a owl:Class ;
    rdfs:subClassOf pkg:Concept ;
    rdfs:label "Specific Topic" .

pkg:Skill a owl:Class ;
    rdfs:subClassOf pkg:Concept ;
    rdfs:label "Skill or Technique" .
```

### Entity Classes
```turtle
pkg:Entity a owl:Class ;
    rdfs:label "Named Entity" .

pkg:Person a owl:Class ;
    rdfs:subClassOf pkg:Entity ;
    rdfs:label "Person" .

pkg:Organization a owl:Class ;
    rdfs:subClassOf pkg:Entity ;
    rdfs:label "Organization" .

pkg:Channel a owl:Class ;
    rdfs:subClassOf pkg:Entity ;
    rdfs:label "Content Channel" .

pkg:Tool a owl:Class ;
    rdfs:subClassOf pkg:Entity ;
    rdfs:label "Tool or Technology" .
```

### Interaction Classes
```turtle
pkg:UserInteraction a owl:Class ;
    rdfs:label "User Interaction" .

pkg:Watch a owl:Class ;
    rdfs:subClassOf pkg:UserInteraction ;
    rdfs:label "Watch Event" .

pkg:Like a owl:Class ;
    rdfs:subClassOf pkg:UserInteraction ;
    rdfs:label "Like Event" .

pkg:Share a owl:Class ;
    rdfs:subClassOf pkg:UserInteraction ;
    rdfs:label "Share Event" .

pkg:Session a owl:Class ;
    rdfs:label "Consumption Session" ;
    rdfs:comment "A period of continuous content consumption" .
```

### ML-Enhanced Classes
```turtle
pkg:Embedding a owl:Class ;
    rdfs:label "Vector Embedding" .

pkg:Community a owl:Class ;
    rdfs:label "Content Community" ;
    rdfs:comment "Detected cluster of related content" .

pkg:SemanticCluster a owl:Class ;
    rdfs:label "Semantic Cluster" ;
    rdfs:comment "Group of semantically similar concepts" .

pkg:TemporalPattern a owl:Class ;
    rdfs:label "Temporal Pattern" ;
    rdfs:comment "Time-based consumption pattern" .
```

## Properties

### Object Properties
```turtle
# Content Relations
pkg:hasTranscript a owl:ObjectProperty ;
    rdfs:domain pkg:Video ;
    rdfs:range pkg:Transcript .

pkg:hasSummary a owl:ObjectProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range pkg:Summary .

pkg:hasKeyPoint a owl:ObjectProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range pkg:KeyPoint .

pkg:publishedBy a owl:ObjectProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range pkg:Channel .

# Concept Relations
pkg:discusses a owl:ObjectProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range pkg:Concept .

pkg:relatedConcept a owl:ObjectProperty ;
    rdfs:domain pkg:Concept ;
    rdfs:range pkg:Concept ;
    owl:SymmetricProperty true .

pkg:broaderConcept a owl:ObjectProperty ;
    rdfs:domain pkg:Concept ;
    rdfs:range pkg:Concept ;
    owl:TransitiveProperty true .

pkg:prerequisiteFor a owl:ObjectProperty ;
    rdfs:domain pkg:Concept ;
    rdfs:range pkg:Concept .

# Entity Relations
pkg:mentions a owl:ObjectProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range pkg:Entity .

pkg:features a owl:ObjectProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range pkg:Person .

pkg:recommends a owl:ObjectProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range pkg:Tool .

# Interaction Relations
pkg:performedBy a owl:ObjectProperty ;
    rdfs:domain pkg:UserInteraction ;
    rdfs:range pkg:User .

pkg:targetContent a owl:ObjectProperty ;
    rdfs:domain pkg:UserInteraction ;
    rdfs:range pkg:Content .

pkg:partOfSession a owl:ObjectProperty ;
    rdfs:domain pkg:UserInteraction ;
    rdfs:range pkg:Session .

# ML Relations
pkg:hasEmbedding a owl:ObjectProperty ;
    rdfs:domain [owl:unionOf (pkg:Content pkg:Concept)] ;
    rdfs:range pkg:Embedding .

pkg:belongsToCommunity a owl:ObjectProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range pkg:Community .

pkg:similarTo a owl:ObjectProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range pkg:Content ;
    owl:SymmetricProperty true .

pkg:inSemanticCluster a owl:ObjectProperty ;
    rdfs:domain pkg:Concept ;
    rdfs:range pkg:SemanticCluster .
```

### Data Properties
```turtle
# Content Properties
pkg:title a owl:DatatypeProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range xsd:string .

pkg:url a owl:DatatypeProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range xsd:anyURI .

pkg:duration a owl:DatatypeProperty ;
    rdfs:domain pkg:Video ;
    rdfs:range xsd:duration .

pkg:publishDate a owl:DatatypeProperty ;
    rdfs:domain pkg:Content ;
    rdfs:range xsd:dateTime .

pkg:transcriptText a owl:DatatypeProperty ;
    rdfs:domain pkg:Transcript ;
    rdfs:range xsd:string .

pkg:summaryText a owl:DatatypeProperty ;
    rdfs:domain pkg:Summary ;
    rdfs:range xsd:string .

# Interaction Properties
pkg:watchTime a owl:DatatypeProperty ;
    rdfs:domain pkg:Watch ;
    rdfs:range xsd:duration .

pkg:watchRatio a owl:DatatypeProperty ;
    rdfs:domain pkg:Watch ;
    rdfs:range xsd:float .

pkg:interactionTime a owl:DatatypeProperty ;
    rdfs:domain pkg:UserInteraction ;
    rdfs:range xsd:dateTime .

pkg:engagementScore a owl:DatatypeProperty ;
    rdfs:domain pkg:UserInteraction ;
    rdfs:range xsd:float .

# ML Properties
pkg:embeddingVector a owl:DatatypeProperty ;
    rdfs:domain pkg:Embedding ;
    rdfs:range xsd:string ;
    rdfs:comment "Base64 encoded vector" .

pkg:embeddingDimension a owl:DatatypeProperty ;
    rdfs:domain pkg:Embedding ;
    rdfs:range xsd:integer .

pkg:similarityScore a owl:DatatypeProperty ;
    rdfs:domain pkg:similarTo ;
    rdfs:range xsd:float .

pkg:communityId a owl:DatatypeProperty ;
    rdfs:domain pkg:Community ;
    rdfs:range xsd:string .

pkg:confidenceScore a owl:DatatypeProperty ;
    rdfs:range xsd:float ;
    rdfs:comment "Confidence score for extracted entities/concepts" .

# Metadata Properties
pkg:lastUpdated a owl:DatatypeProperty ;
    rdfs:range xsd:dateTime .

pkg:processedBy a owl:DatatypeProperty ;
    rdfs:range xsd:string ;
    rdfs:comment "Model/algorithm used for processing" .

pkg:tokenCount a owl:DatatypeProperty ;
    rdfs:domain pkg:Transcript ;
    rdfs:range xsd:integer .
```

## SHACL Constraints
```turtle
@prefix sh: <http://www.w3.org/ns/shacl#> .

pkg:VideoShape a sh:NodeShape ;
    sh:targetClass pkg:YouTubeVideo ;
    sh:property [
        sh:path pkg:title ;
        sh:minCount 1 ;
        sh:maxCount 1 ;
        sh:datatype xsd:string
    ] ;
    sh:property [
        sh:path pkg:url ;
        sh:minCount 1 ;
        sh:maxCount 1 ;
        sh:pattern "^https://.*youtube\\.com/.*"
    ] ;
    sh:property [
        sh:path pkg:hasTranscript ;
        sh:maxCount 1
    ] .

pkg:EmbeddingShape a sh:NodeShape ;
    sh:targetClass pkg:Embedding ;
    sh:property [
        sh:path pkg:embeddingDimension ;
        sh:equals 768 ;  # Gemma embedding dimension
        sh:minCount 1
    ] .
```

## Named Graph Structure
```turtle
# User-specific named graph pattern
<http://personalknowledgegraph.ai/graph/{user_id}> {
    # All user-specific triples go here
    pkgi:user_{user_id} a pkg:User ;
        rdfs:label "User Profile" .
    
    # User's content and interactions
    pkgi:video_{video_id} a pkg:YouTubeVideo ;
        pkg:title "..." .
}

# Shared knowledge graph (optional)
<http://personalknowledgegraph.ai/graph/shared> {
    # Shared concepts, entities that are user-independent
    pkgi:concept_ai a pkg:Domain ;
        rdfs:label "Artificial Intelligence" .
}
```

## Query Templates for AI Agent

### Template 1: Find Related Content
```sparql
PREFIX pkg: <http://personalknowledgegraph.ai/ontology/>
SELECT ?content ?title ?similarity
FROM <NAMED_GRAPH_PLACEHOLDER>
WHERE {
    ?content pkg:discusses ?concept .
    ?searchContent pkg:discusses ?concept .
    ?searchContent pkg:title "SEARCH_TERM" .
    ?content pkg:title ?title .
    ?content pkg:similarTo ?searchContent .
    ?similarity pkg:similarityScore ?score .
}
ORDER BY DESC(?score)
LIMIT 10
```

### Template 2: Concept Evolution Over Time
```sparql
PREFIX pkg: <http://personalknowledgegraph.ai/ontology/>
SELECT ?concept ?date (COUNT(?content) as ?frequency)
FROM <NAMED_GRAPH_PLACEHOLDER>
WHERE {
    ?content pkg:discusses ?concept .
    ?interaction pkg:targetContent ?content .
    ?interaction pkg:interactionTime ?date .
    FILTER(?date >= "START_DATE"^^xsd:dateTime)
}
GROUP BY ?concept ?date
ORDER BY ?date
```

### Template 3: Community Detection Results
```cypher
MATCH (v:Video)-[:BELONGS_TO_COMMUNITY]->(c:Community {id: $communityId})
WHERE v.graph = 'NAMED_GRAPH_PLACEHOLDER'
RETURN v.title, v.url, c.label
ORDER BY v.engagementScore DESC
```