# Usage

This library contains the `DSFF` class that can:

- Behave as a context manager
- Have items got (`data` and `features` return the related worksheets) or set (for setting, in order of precedence, standard XSLX properties and metadata contained in the `description` property)
- Write data, features and metadata
- Convert to the [ARFF](https://waikato.github.io/weka-wiki/formats_and_processing/arff_stable/) (for use with the [Weka](https://www.cs.waikato.ac.nz/ml/weka) framework), [CSV](https://www.rfc-editor.org/rfc/rfc4180) or [SQLite DB](https://www.sqlite.org/fileformat.html) formats or to a [FilelessDataset structure](https://docker-packing-box.readthedocs.io/en/latest/usage/datasets.html) (from the [Packing Box](https://github.com/packing-box/docker-packing-box))

-----

## Modes

The `DSFF` class can be instantiated using a mode of file operation. It works similarly to the native `file.open` function but with a more reduced set of modes. The following table indicates what each mode allows:

Modes | r | r+ | w | w+
:----:|:-:|:--:|:-:|:--:
Read | * | * |  | *
Write |  | * | * | *
Create |  |  | * | *
Truncate |  |  | * | *

!!! note "Bound methods for conversions"

    The `to_*` (e.g. `to_arff`) and `from_*` (e.g. `from_arff`) methods are bound to every DSFF instance, whatever the mode. The `save` method is only bound when *Write* is available (`r+`, `w` and `w+`).

## Conversions

A DSFF can be converted from and to each of the following formats. Click on an icon to open the reference of the format.

```mermaid
---
config:
  themeCSS: |
    .labelBkg, .image-shape, .image-shape p { background: none; }
    .nodeLabel, .nodeLabel p, .cluster span { color: var(--md-mermaid-label-fg-color); font-family: var(--md-mermaid-font-family); }
    a .nodeLabel { text-decoration: underline; }
---
flowchart LR
    ARFF@{ img: "img/formats/arff.svg", label: "ARFF", pos: "b", w: 56, h: 56, constraint: "on" }
    CSV@{ img: "img/formats/csv.svg", label: "CSV", pos: "b", w: 56, h: 56, constraint: "on" }
    DB@{ img: "img/formats/db.svg", label: "SQLite DB", pos: "b", w: 56, h: 56, constraint: "on" }
    DS@{ img: "img/formats/dataset.svg", label: "FilelessDataset", pos: "b", w: 56, h: 56, constraint: "on" }
    DSFF@{ img: "img/logo.png", label: " ", pos: "b", w: 110, h: 110, constraint: "on" }
    subgraph ARROW["Apache Arrow"]
        FEA@{ img: "img/formats/feather.svg", label: "Feather", pos: "b", w: 56, h: 56, constraint: "on" }
        ORC@{ img: "img/formats/orc.svg", label: "ORC", pos: "b", w: 56, h: 56, constraint: "on" }
        PQ@{ img: "img/formats/parquet.svg", label: "Parquet", pos: "b", w: 56, h: 56, constraint: "on" }
    end
    ARFF & CSV & DB & DS <--> DSFF
    DSFF <--> FEA & ORC & PQ
    click ARFF href "https://waikato.github.io/weka-wiki/formats_and_processing/arff_stable/" "ARFF reference"
    click CSV href "https://www.rfc-editor.org/rfc/rfc4180" "CSV reference"
    click DB href "https://www.sqlite.org/fileformat.html" "SQLite DB reference"
    click DS href "https://docker-packing-box.readthedocs.io/en/latest/usage/datasets.html" "FilelessDataset reference"
    click FEA href "https://arrow.apache.org/docs/python/feather.html" "Feather reference"
    click ORC href "https://orc.apache.org/specification/" "ORC reference"
    click PQ href "https://parquet.apache.org/docs/file-format/" "Parquet reference"
    click DSFF href "internals.html#file-format" "How a DSFF file is structured"
    classDef icon fill:transparent,stroke:transparent
    class ARFF,CSV,DB,DS,DSFF,FEA,ORC,PQ icon
    style ARROW fill:transparent,stroke:#8a94a6,stroke-dasharray:5 4
    linkStyle default stroke:#3776ab,stroke-width:2px
```

Direction | Methods | Modes
:--|:--|:--
From another format to DSFF | `from_arff`, `from_csv`, `from_dataset`, `from_db`, `from_feather`, `from_orc`, `from_parquet` | `r+`, `w`, `w+`
From DSFF to another format | `to_arff`, `to_csv`, `to_dataset`, `to_db`, `to_feather`, `to_orc`, `to_parquet` | any, provided that the DSFF holds data

The [Apache Arrow](https://arrow.apache.org/) formats (Feather, ORC and Parquet) require the `arrow` extra (see [Installation](installation.md)).

!!! warning "Lossy conversions"
    
    The following conversions only preserve the data (not the dictionary of features or metadata):
    
    - DSFF to [CSV](https://www.rfc-editor.org/rfc/rfc4180)
    - DSFF to [ORC](https://orc.apache.org/)

-----

## Usage

**Creating a DSFF from a FilelessDataset**

```python
>>> import dsff
>>> with dsff.DSFF() as f:
    f.write("/path/to/my-dataset")  # folder of a FilelessDataset (containing data.csv, features.json and metadata.json)
# while leaving the context, ./my-dataset.dsff is created
```

**Creating an [ARFF](https://waikato.github.io/weka-wiki/formats_and_processing/arff_stable/) file from a DSFF**

```python
>>> import dsff
>>> with dsff.DSFF("my-dataset.dsff") as f:
    f.to_arff()  # creates ./my-dataset.arff
```

**Creating a [CSV](https://www.rfc-editor.org/rfc/rfc4180) file from a DSFF**

```python
>>> import dsff
>>> with dsff.DSFF("my-dataset.dsff") as f:
    f.to_csv()  # creates ./my-dataset.csv
```

**Creating a [SQLDB](https://www.sqlite.org/fileformat.html) file from a DSFF**

```python
>>> import dsff
>>> with dsff.DSFF("my-dataset.dsff") as f:
    f.to_db()  # creates ./my-dataset.db
```

**Creating a FilelessDataset from a DSFF**

```python
>>> import dsff
>>> with dsff.DSFF("/path/to/my-dataset.dsff") as f:
    f.to_dataset()  # creates ./[dsff-title] with data.csv, features.json and metadata.json
```

**Creating a Feather dataset from a DSFF**

```python
>>> import dsff
>>> with dsff.DSFF("/path/to/my-dataset.dsff") as f:
    f.to_feather()  # creates ./my-dataset.feather
```

**Creating an ORC dataset from a DSFF**

```python
>>> import dsff
>>> with dsff.DSFF("/path/to/my-dataset.dsff") as f:
    f.to_orc()  # creates ./my-dataset.orc
```

**Creating a Parquet dataset from a DSFF**

```python
>>> import dsff
>>> with dsff.DSFF("/path/to/my-dataset.dsff") as f:
    f.to_parquet()  # creates ./my-dataset.parquet
```

